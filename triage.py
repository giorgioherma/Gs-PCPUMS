"""Conservative discovery triage using the pinned Scanner A market snapshot."""
import argparse
import json
import re
from collections import defaultdict
from functools import lru_cache
from statistics import median
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from resale import EU, cohort, valuation_condition
from discovery_index import digest, price_admitted
from recognition import recognize_fields, MOBILE, CAUTION
from approximate_sales import reference_index as approximate_index
from fx_rates import verify_table, quote as fx_quote
from hwindex import (model_index as hwindex_model_index, exact_title_index, title_key,
                     signal as hwindex_signal, approximate_index as hwindex_approximate_index, approximate_candidates, pc_group_index, pc_group_candidates)

TERMINAL = {'expired', 'withdrawn', 'sold_unknown', 'verified_sale'}
STATES = TERMINAL | {'active', 'unresolved', 'fetch_failed', 'review_required'}
OFFER_TYPES = {'hardware', 'irrelevant', 'wanted_only', 'non_offer', 'unknown'}
STRATEGIES = {'component', 'complete_pc', 'partout', 'assembly'}


def proof(value):
    return isinstance(value, str) and value.strip().lower() not in {'', 'unknown', 'none'}


def stamp(value):
    if not isinstance(value, str) or not value.endswith('Z'):
        raise ValueError('UTC observation required')
    return datetime.fromisoformat(value)


def amount(value):
    try:
        d = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError('Invalid EUR amount') from exc
    if not d.is_finite() or d < 0 or d != d.quantize(Decimal('.01')):
        raise ValueError('Invalid EUR amount')
    return d


def key(unit):
    if unit.get('kind') not in {'component', 'desktop'} or unit.get('basis') != 'item':
        return None
    try:
        return (unit['kind'], *cohort(unit))
    except (KeyError, ValueError, AttributeError, TypeError):
        return None


# The fast screen is a review-scheduling hint, not a resale forecast or final
# rejection. Keep country and price evidence types separate.
MEDIAN_SCREEN_POLICY = "highest-country-sale-median-v2-two-condition"


def _single_model(recognition):
    claims = recognition.get("model_claims", [])
    if not claims or recognition.get("warnings"):
        return None
    models = set()
    for c in claims:
        if (c.get("status") != "catalog_candidate" or c.get("context_warning")
                or c.get("mobile_context") or len(c.get("compatible_ids", [])) != 1):
            return None
        identity = c["compatible_ids"][0]
        capacity = None
        if c["kind"] == "gpu":
            capacity = c.get("vram_claim_gb")
            if capacity is None:
                options = next((r.get("vram_options_gb", []) for r in c["candidates"]
                                if r["id"] == identity), [])
                if len(options) != 1:
                    return None
                capacity = options[0]
        models.add((c["kind"], identity, capacity))
    return next(iter(models)) if len(models) == 1 else None


@lru_cache(maxsize=4096)
def _sku_model(sku):
    return _single_model(recognize_fields([("admitted sku", sku)]))


def condition_group(unit):
    """Exact SKU and item-price basis; packaging/warranty remain metadata."""
    condition = valuation_condition(unit.get("condition"))
    if key(unit) is None or condition is None:
        return None
    return ("exact", unit["kind"], unit["sku"], condition)


class SaleMedianIndex:
    """Derived from admitted price evidence; broad chip groups are screen-only."""
    def __init__(self, body):
        self.groups = defaultdict(lambda: defaultdict(lambda: {"paid": {}, "approximate": {}}))
        self.members = defaultdict(set)
        self.cached = {}
        # Respect the exact verified paid membership, including window/relist rules.
        paid = {i for ref in body.get("references", []) for c in ref["by_country"].values()
                for i in c.get("paid", {}).get("ids", [])}
        for row in body.get("valuation_rows", []):
            if row.get("status") == "verified_sale" and row["item_id"] in paid:
                self._add(row, row["item_id"], row["paid_eur"], "paid", 1)
        for row in body.get("approximate_sales", {}).get("rows", []):
            self._add(row, row["item"], row["ask_eur"], "approximate", row["weight"])

    def _add(self, row, item, price, price_type, weight):
        k = condition_group(row)
        # Raw faulty evidence stays in the archive, never in normal medians.
        if k is None or row["origin"] not in EU:
            return
        value = (amount(price), weight)
        if value[0] <= 0:
            return
        groups = [k]
        model = _sku_model(row["sku"]) if row["kind"] == "component" else None
        if model is not None:
            groups.append(("model", *model, valuation_condition(row["condition"])))
        for group in groups:
            samples = self.groups[group][row["origin"]][price_type]
            if samples.setdefault(item, value) != value:
                raise ValueError("Conflicting median sample identity")
            self.members[group].add(item)

    def medians(self, group, excluded=()):
        overlap = frozenset(excluded) & self.members.get(group, set())
        if not overlap and group in self.cached:
            return self.cached[group]
        markets = []
        for country, samples in sorted(self.groups.get(group, {}).items()):
            # A real payment takes precedence over provisional evidence in
            # that country. Never mix payments with sale-associated asks.
            paid = {i: p for i, p in samples["paid"].items() if i not in overlap}
            approx = {i: p for i, p in samples["approximate"].items()
                      if i not in overlap and i not in paid}
            sample = paid or approx
            if not sample:
                continue
            values = [price for price, weight in sample.values() for _ in range(weight)]
            markets.append(dict(country=country, median_eur=str(median(values)),
                                n=len(sample), paid_n=len(paid), approximate_n=len(approx),
                                price_type="verified_paid" if paid else "sale_associated_ask_weighted",
                                provisional=not paid or len(sample) == 1,
                                sample_revision=digest({i: [str(p), w] for i, (p, w) in sample.items()})))
        # Break equal-price ties by paid evidence, sample size, then country.
        markets.sort(key=lambda r: (-Decimal(r["median_eur"]), r["price_type"] != "verified_paid",
                                    -r["n"], r["country"]))
        if not overlap and group in self.groups:
            self.cached[group] = markets
        return markets



def _pc_partial_medians(recognized, market, excluded):
    """Same-country partial CPU/GPU subtotal, never a whole-PC valuation."""
    recog = recognized.get("recognition", {})
    hints = {h["type"] for h in recognized.get("condition_hints", [])}
    if "used_claimed" not in hints or hints & {"new_claimed", "new_open", "new_sealed", "refurbished", "faulty", "untested"}:
        return []
    by_country = defaultdict(list)
    for kind in ("cpu", "gpu"):
        model = _single_model(dict(model_claims=[c for c in recog.get("model_claims", []) if c["kind"] == kind],
                                   warnings=[w for w in recog.get("warnings", []) if w["kind"] == kind]))
        if model is None:
            continue
        group = ("model", *model, "used_working")
        for r in market.sale_medians.medians(group, excluded):
            by_country[r["country"]].append(dict(r, match_group=list(group)))
    result = []
    for country, units in sorted(by_country.items()):
        total = sum((Decimal(u["median_eur"]) for u in units), Decimal(0))
        result.append(dict(country=country, partial_subtotal_eur=str(total),
                           units=units, included_and_working_unverified=True,
                           whole_system_value_unknown=True))
    return sorted(result, key=lambda r: (-Decimal(r["partial_subtotal_eur"]), r["country"]))


def median_detail_screen(record, recognized, facts, overlay, market):
    """Category-summary prioritization with durable revision-bound skip identity.

    Only clear standalone CPU/GPU summaries or explicitly reviewed single units
    can be deferred by this rule. A generic PC, bundle, ambiguous variant or
    missing evidence remains reviewable. The old economic review is independent.
    """
    base = dict(policy=MEDIAN_SCREEN_POLICY, listing_key=record["key"],
                source=record["source"], listing_id=record["listing_id"],
                material_revision=record["material_revision"],
                valuation_revision=market.revision, decision="review",
                reason="unknown_or_incomplete_summary")
    def finish(**changes):
        if base.get("category_inferred_from_unambiguous_model") and changes.get("decision")=="defer":
            changes.update(decision="review",reason="inferred_category_not_safe_to_defer")
        if base.get('hwindex_priority') and changes.get('decision') != 'priority':
            changes.update(decision='priority', reason='hwindex_bargain_candidate',
                           historical_screen_only=True)
        result = dict(base, **changes)
        return dict(result, screen_id=digest(result))

    fields = record["fields"]
    def value(name):
        return fields.get(name, {}).get("value")

    if record["listing_id"] is None or any(f["alternatives"] for f in fields.values()):
        return finish(reason="identity_or_material_conflict")
    if record["key"] in getattr(market, "disputed_aliases", set()):
        return finish(reason="crosspost_requires_review")
    if overlay and (overlay.get("candidate") or overlay.get("completion_proof")):
        return finish(reason="explicit_detailed_route_review")
    if facts and (facts.get("status") != "active" or facts.get("offer_type") != "hardware"):
        return finish(reason="offer_or_availability_unresolved")
    if market.revision is None:
        return finish(reason="no_valuation")
    currency, native = value("currency"), value("price")
    if not price_admitted(record):
        # Preserve evidence, but do not screen an unverified historical ask.
        currency,native=None,None
        base["price_admission_withheld"]=True
    if not currency or native is None:
        # A feed-only title is a reason to check price, not a cheap offer.
        # No synthetic asking price, profit, or purchase alert.
        if native is None:
            title = value("title") or ""
            category = value("category_hint")
            recog = recognized.get("recognition", {})
            hints = {x["type"] for x in recognized.get("condition_hints", [])}
            if (category in ("cpu","gpu","desktop","mixed","misc-components","components") and not hints & {"faulty","untested"}
                    and not MOBILE.search(title) and not CAUTION.search(title)
                    and not recog.get("warnings") and not re.search(
                        r"(?i)\b(?:wanted|kupim|kupujem|koupím|kúpim|poptávka|dopyt|suche)\b", title)):
                models = {}
                for kind in ("cpu","gpu"):
                    if category in ("cpu","gpu") and category != kind:
                        continue
                    model = _single_model(dict(model_claims=[c for c in recog.get("model_claims",[]) if c["kind"]==kind],warnings=[]))
                    ext = market.hwindex_for(model,None) or market.hwindex_exact(kind,title,None)
                    if ext:
                        models[kind] = ext
                approx = market.hwindex_approximate(title,category,None,models.keys())
                if models or approx:
                    return finish(decision="priority",reason="hwindex_model_price_lookup_required",
                        price_lookup_required=True,price_unknown=True,net_profit_unknown=True,
                        price_lookup_context=dict(exact_model_contexts=models,approximate_model_context=approx))
        return finish(reason="no_supported_eur_ask")
    try:
        if currency == "EUR":
            ask = amount(native)
        elif getattr(market, "fx_table", None) is not None:
            normalized = fx_quote(native,currency,market.fx_table,
                                  market.cutoff.isoformat().replace("+00:00","Z"),verified=True)
            ask = amount(normalized["ask_eur"])
            base["fx_conversion"] = normalized
        else:
            return finish(reason="no_supported_eur_ask")
    except (ValueError, ArithmeticError):
        return finish(reason="ambiguous_or_unsupported_ask" if currency != "EUR" else "ambiguous_ask")
    if ask <= 0:
        return finish(reason="ambiguous_ask")
    base["ask_eur"] = str(ask)

    if facts and facts.get("ask_eur") is not None:
        try:
            if amount(facts["ask_eur"]) != ask:
                return finish(reason="reviewed_ask_conflicts")
        except (ValueError, ArithmeticError):
            return finish(reason="ambiguous_reviewed_ask")

    # Category labels are hints, not proof of standalone inclusion.
    category = value("category_hint")
    reviewed = bool(facts and facts.get("kind") == "component")
    summary = " ".join(str(value(f) or "") for f in ("title", "description", "specs", "terms"))
    pc_hint = (category in ("desktop", "desktops") or
               bool(facts and facts.get("kind") in {"desktop", "bundle"}) or
               any(h["type"] == "desktop" for h in recognized.get("offer_hints", [])))
    if re.search(r"(?i)(?:\b(?:wahlweise|optional|izbira|zamjena|menjava|swap|trade|kupim|kupujem|wanted|suche)\b|\b\d+\s*(?:kos(?:ov)?|komada|pcs|pieces|stück)\b|\b(?:(?:[2-9]|[1-9]\d)\s*|\d+\s+)[x×]\s*(?:RTX|GTX|RX|Ryzen|CPU|GPU|Intel|AMD)\b)", summary):
        return finish(reason="alternative_bundle_quantity_or_wanted_signal")
    if not pc_hint and re.search(r"(?i)(?:\s\+\s|\b(?:lot|kit|bundle|komplet|paket|set|konvolut)\b)",summary):
        return finish(reason="alternative_bundle_quantity_or_wanted_signal")
    excluded = market.excluded(dict(listing=record["key"], source=record["source"],
                                   listing_id=record["listing_id"]))
    recognition = recognized.get("recognition", {})
    hints = {h["type"] for h in recognized.get("condition_hints", [])}
    exact_kinds = {kind for kind in ("cpu","gpu") if _single_model(dict(
        model_claims=[c for c in recognition.get("model_claims",[]) if c["kind"]==kind],
        warnings=[w for w in recognition.get("warnings",[]) if w["kind"]==kind]))}
    approx = market.hwindex_approximate(value("title"), category, ask, exact_kinds)
    uncertain_kinds = set()
    if approx:
        base["hwindex_approximate_context"] = approx
        uncertain_kinds = {c["kind"] for m in approx["matches"] for c in m["candidates"]}
        base["hwindex_priority"] = (approx["possible_discovery_hit"]
            and not hints & {"faulty","untested"} and not MOBILE.search(summary)
            and not CAUTION.search(summary) and not recognition.get("warnings"))
        if not pc_hint:
            return finish(decision="priority" if base["hwindex_priority"] else "review",
                          reason="hwindex_approximate_model_requires_verification")
    if pc_hint:
        # External German aggregate is a discovery signal, not system or net value.
        recog = recognized.get('recognition', {})
        hints = {h['type'] for h in recognized.get('condition_hints', [])}
        if not hints & {'faulty', 'untested'} and not recog.get('warnings') and not MOBILE.search(summary) and not CAUTION.search(summary):
            signals = []
            for kind in ('cpu', 'gpu'):
                if kind in uncertain_kinds:
                    continue
                model = _single_model(dict(model_claims=[c for c in recog.get('model_claims', []) if c['kind'] == kind], warnings=[]))
                ext = market.hwindex_for(model, ask)
                # A uniquely matched explicit provider model claim can cover
                # catalogue gaps; never infer missing VRAM or suffix variants.
                if ext is None and model is None:
                    claims=[c for c in recog.get("model_claims",[]) if c["kind"]==kind]
                    if claims and all(c["status"]=="unrecognized_or_incomplete_model"
                            and not c["compatible_ids"] and not c["context_warning"]
                            and not c["mobile_context"] for c in claims):
                        options=[market.hwindex_exact(kind,c["raw"],ask) for c in claims]
                        if all(options) and len({s["product_id"] for s in options})==1:
                            ext=options[0]
                if ext:
                    signals.append(dict(ext, component_kind=kind, inclusion_and_condition_unverified=True))
            support = market.hwindex_pc_groups(recog,summary)
            if signals or support:
                recent = [s for s in signals if s['median_basis'] == '30_day']
                subtotal = sum((Decimal(s['median_eur']) for s in recent), Decimal(0))
                supporting_subtotal = sum((Decimal(s['median_eur']) for s in support), Decimal(0))
                combined = subtotal + supporting_subtotal
                base['hwindex_pc_context'] = dict(units=signals, supporting_groups=support,
                    recent_partial_subtotal_eur=str(subtotal), supporting_group_subtotal_eur=str(supporting_subtotal),
                    provisional_combined_subtotal_eur=str(combined),
                    subtotal_basis="recent German component medians; supporting specification groups; inclusion unverified",
                    whole_system_value_unknown=True, net_profit_unknown=True,
                    component_inclusion_unverified=True, unpriced_slots=sorted(
                        {"cpu","gpu","ram","motherboard","psu","ssd","hdd","cooler","case"} -
                        {s["component_kind"] for s in signals+support}))
                base['hwindex_priority'] = bool(base.get('hwindex_priority')) or any(s['component_kind'] == 'gpu' and Decimal(s['median_eur']) > ask for s in recent) or (len(recent) == 2 and subtotal > ask) or bool(recent and support and combined > ask)
                if recent and support and combined > ask and subtotal <= ask:
                    base["hwindex_pc_context"]["supporting_groups_triggered_review"]=True
        safe_recognized = recognized
        if uncertain_kinds:
            safe_recognized = dict(recognized, recognition=dict(recognition,
                model_claims=[c for c in recognition.get("model_claims",[]) if c["kind"] not in uncertain_kinds]))
        contexts = _pc_partial_medians(safe_recognized, market, excluded)
        if contexts and Decimal(contexts[0]["partial_subtotal_eur"]) > ask:
            return finish(decision="priority", reason="partial_same_country_cpu_gpu_medians_above_ask",
                          partial_pc_context=contexts, selected_partial_country=contexts[0]["country"],
                          gross_difference_eur=str(Decimal(contexts[0]["partial_subtotal_eur"]) - ask),
                          historical_screen_only=True)
        return finish(reason="multiple_strategy_offer", partial_pc_context=contexts)
    if category in ("mixed","misc-components","components") and not reviewed:
        # Broad component category: a unique model can schedule verification,
        # but mixed-part hints or unknown offers remain reviewable.
        single = _single_model(recognition)
        component_kinds = {h["type"] for h in recognized.get("component_hints",[])}
        if single and component_kinds <= {single[0]} and not recognized.get("multi_component_review"):
            category = single[0]
            base["category_inferred_from_unambiguous_model"]=True
    if category not in ("cpu", "gpu") and not reviewed:
        return finish(reason="unknown_or_multiple_strategy_offer")
    if recognized.get("offer_hints") or recognized.get("multi_component_review"):
        return finish(reason="multiple_strategy_offer")
    recognition = recognized.get("recognition", {})
    model = _single_model(recognition)
    hints = {h["type"] for h in recognized.get("condition_hints", [])}
    # Strict exact-title fallback for legacy catalogue gaps. Summary-only,
    # used or unknown condition, no conflicting/contextual claim. This path
    # never defers or completes a review.
    if (model is None and category in ("cpu", "gpu") and not reviewed
            and not recognition.get("warnings")
            and not any(value(f) for f in ("description", "specs", "terms"))
            and not hints & {"new_claimed", "new_open", "new_sealed", "refurbished", "faulty", "untested"}
            and all(c["status"] == "unrecognized_or_incomplete_model"
                    and c["kind"] == category and not c["compatible_ids"]
                    and not c["context_warning"] and not c["mobile_context"]
                    for c in recognition.get("model_claims", []))):
        ext = market.hwindex_exact(category, value("title"), ask)
        if ext:
            base["hwindex_context"] = ext
            base["hwindex_priority"] = ext["discovery_hit"]
            base["condition_context"] = "seller condition claim or unknown; condition unverified"
            return finish(reason="hwindex_exact_title_review")
    if recognition.get("model_claims") and model is None:
        return finish(reason="model_or_variant_uncertain")
    if category in ("cpu", "gpu") and (model is None or model[0] != category):
        return finish(reason="category_model_uncertain")
    if hints & {"faulty", "untested"}:
        return finish(reason="condition_requires_review")
    exact = facts.get("match") if reviewed and proof(facts.get("match_proof")) else None
    unit = dict(exact, kind="component") if exact else {}
    group = None
    condition = None
    if key(unit) is not None:
        raw_condition = unit["condition"]
        condition = valuation_condition(raw_condition)
        if condition is None:
            return finish(reason="condition_requires_review")
        if ((condition == "used_working" and "new_sealed" in hints)
                or (condition == "new_sealed" and hints & {"used_claimed", "new_open", "refurbished"})):
            return finish(reason="condition_conflict")
        if raw_condition == "used_working" and "new_claimed" in hints and not hints & {"new_open", "refurbished"}:
            return finish(reason="condition_conflict")
        base["reviewed_condition"] = raw_condition
        base["valuation_condition"] = condition
        group = condition_group(unit)
        if model and _sku_model(unit["sku"]) != model:
            return finish(reason="reviewed_model_conflict")
    elif model is not None:
        if "used_claimed" in hints and not hints & {"new_claimed", "new_open", "new_sealed", "refurbished"}:
            condition = "used_working"
            base["condition_context"] = "used category or seller claim; working condition unverified"
            base["valuation_condition"] = condition
            group = ("model", *model, condition)
        else:
            if not hints & {"new_claimed","new_open","new_sealed","refurbished","faulty","untested"}:
                ext = market.hwindex_for(model,ask)
                if ext:
                    base["hwindex_context"] = ext
                    base["hwindex_priority"] = ext["discovery_hit"]
                    base["condition_context"] = "unknown condition; provider discovery only, no resale cohort"
                    return finish(reason="hwindex_condition_unknown_requires_review")
            return finish(reason="condition_not_comparable")
    if group is None:
        return finish(reason="no_comparable_model_or_cohort")
    if model is not None and condition == 'used_working':
        ext = market.hwindex_for(model, ask)
        if ext:
            base['hwindex_context'] = ext
            base['hwindex_priority'] = ext['discovery_hit']
    markets = market.sale_medians.medians(group, excluded)
    # An explicit exact match remains the primary bracket. A separately
    # identified chip/model group is a discovery-only fallback if none exists.
    if not markets and group[0] == "exact" and model is not None:
        group = ("model", *model, condition)
        markets = market.sale_medians.medians(group, excluded)
    if not markets:
        return finish(reason="no_admitted_sale_median", match_group=list(group))
    selected = markets[0]
    spread = Decimal(selected["median_eur"]) - ask
    return finish(decision="priority" if spread > 0 else "defer",
                  reason="ask_below_highest_country_median" if spread > 0 else "ask_at_or_above_highest_country_median",
                  match_group=list(group), selected=selected, country_medians=markets,
                  gross_difference_eur=str(spread),
                  historical_screen_only=True, recheck_on_material_or_valuation_change=True)


class MarketContext:
    def __init__(self, snapshot, document):
        self.revision = self.age = None
        self.sale_medians = SaleMedianIndex({})
        self.hwindex = None
        self.hwindex_models = {}
        self.hwindex_titles = {}
        self.hwindex_approx = {}
        self.hwindex_pc_group_index = ({},{})
        self.fresh = False
        self.index, self.estimates, self.aliases, self.observations = {}, {}, {}, {}
        self.approximate_rows, self.approximate, self._filtered_approximate = [], {}, {}
        self.cutoff = stamp(document['cutoff'])
        self.fx_table = document.get('fx_table')
        if self.fx_table is not None:
            verify_table(self.fx_table,document['cutoff'])
        limit = document.get('max_valuation_age_seconds')
        if limit is not None and (type(limit) is not int or limit < 0):
            raise ValueError('Invalid explicit freshness limit')
        if snapshot is None:
            if document.get('valuation_revision') is not None:
                raise ValueError('Requested valuation is missing')
            return
        from scanners import verify
        body = verify(snapshot)
        self.sale_medians = SaleMedianIndex(body)
        self.hwindex = body.get('hwindex')
        if self.hwindex is not None:
            self.hwindex_models = hwindex_model_index(self.hwindex, _sku_model)
            self.hwindex_titles = exact_title_index(self.hwindex)
            self.hwindex_approx = hwindex_approximate_index(self.hwindex)
            self.hwindex_pc_group_index = pc_group_index(self.hwindex)
        self.revision = snapshot['revision']
        if document.get('valuation_revision') != self.revision:
            raise ValueError('Requested valuation revision differs')
        age = (self.cutoff - stamp(body['cutoff'])).total_seconds()
        if age < 0:
            raise ValueError('Future valuation')
        self.age = int(age)
        self.fresh = limit is not None and age <= limit
        self.index = {(r['kind'], *cohort(r)): r for r in body['references']}
        self.approximate_rows = body.get('approximate_sales', {}).get('rows', [])
        self.approximate = approximate_index(self.approximate_rows)
        self.aliases = {(a['source'], a['listing_id']): a['item'] for a in body['aliases']}
        for r in body['valuation_rows']:
            self.observations.setdefault(r['item_id'], []).append(r['observed_utc'])
        for e in body.get('resale_estimates', []):
            self.estimates.setdefault((key(e), e['country']), []).append(e)

    def hwindex_for(self, model, ask):
        r = self.hwindex_models.get(model)
        return hwindex_signal(self.hwindex, r, ask, self.cutoff.isoformat().replace('+00:00', 'Z')) if r else None

    def hwindex_exact(self, kind, title, ask):
        r = self.hwindex_titles.get((kind, title_key(kind, title or "")))
        if not r:
            return None
        ext = hwindex_signal(self.hwindex, r, ask, self.cutoff.isoformat().replace("+00:00", "Z"))
        return dict(ext, match_basis="provider_exact_title_only", inclusion_and_condition_unverified=True) if ext else None

    def hwindex_approximate(self, title, category, ask, exact_kinds):
        matches = approximate_candidates(self.hwindex_approx, title, category, exact_kinds)
        if not matches:
            return None
        candidates = []
        for m in matches:
            options = []
            for r in m["candidates"]:
                sig = hwindex_signal(self.hwindex, r, ask, self.cutoff.isoformat().replace("+00:00","Z"))
                options.append(dict(product_id=r["produkt_id"], model=r["produkt"],
                    kind="cpu" if r["kategorie"]=="Prozessoren" else "gpu",
                    discovery_ceiling_eur=sig["discovery_ceiling_eur"] if sig else None,
                    possible_discovery_hit=bool(sig and sig["discovery_hit"]), source=r["seite"]))
            candidates.append(dict(raw=m["raw"], number=m["number"], candidates=options))
        return dict(match_basis="approximate_title_review_only", matches=candidates,
                    possible_discovery_hit=any(c["possible_discovery_hit"] for m in candidates for c in m["candidates"]),
                    exact_model_unverified=True, valuation_authorized=False, net_profit_unknown=True)

    def hwindex_pc_groups(self, recognition, summary):
        result=[]
        for kind,r in pc_group_candidates(self.hwindex_pc_group_index,recognition,summary):
            if r["median_30_tage"] is None:
                continue
            sig=hwindex_signal(self.hwindex,r,None,self.cutoff.isoformat().replace("+00:00","Z"))
            result.append(dict(sig,component_kind=kind,match_basis="provider_specification_group",
                exact_sku_unverified=True,inclusion_and_condition_unverified=True,valuation_authorized=False))
        return result

    def excluded(self, row):
        ids = {row['listing']}
        alias = self.aliases.get((row.get('source'), row.get('listing_id')))
        if alias is not None:
            ids.add(alias)
        return ids

    def countries(self, unit):
        k = key(unit)
        return set(self.index.get(k, {}).get('by_country', {})) | set(self.approximate.get(k, {}))

    def prices(self, unit, country, excluded):
        k = key(unit)
        data = self.index.get(k, {}).get('by_country', {}).get(country, {})
        result, admitted, highs, withheld = {}, set(), [], False
        for label in ('paid', 'ask'):
            stats = data.get(label, {})
            ids = set(stats.get('ids', []))
            if ids & excluded:
                withheld = True
            if stats.get('n') and ids and not (ids & excluded):
                result[label] = {f: stats[f] for f in ('n', 'ids', 'min_eur', 'median_eur', 'max_eur')}
                result[label]['observation_dates_utc'] = sorted({t for i in ids for t in self.observations.get(i, [])})
                admitted.update(ids)
                highs.append(amount(stats['max_eur']))
        estimates = [e for e in self.estimates.get((k, country), [])
                     if e['evidence_ids'] and set(e['evidence_ids']) <= admitted]
        highs.extend(amount(e['price_high_eur']) for e in estimates)
        original = self.approximate.get(k, {}).get(country, {})
        if set(original.get('ids', [])) & excluded:
            withheld = True
        cache_key = tuple(sorted(excluded))
        if cache_key not in self._filtered_approximate:
            self._filtered_approximate[cache_key] = approximate_index(self.approximate_rows, excluded)
        proxy = self._filtered_approximate[cache_key].get(k, {}).get(country)
        if proxy:
            highs.append(amount(proxy['max_eur']))  # research signal, not a paid price or hard upper bound
        result = dict(country=country, cohort=list(k) if k else None, paid=result.get('paid'),
                      asks=result.get('ask'), estimates=estimates, self_reference_withheld=withheld,
                      highest_supported_eur=str(max(highs)) if highs else None)
        if proxy:
            result['approximate_sale_context'] = proxy
        return result


def economic_signals(row, market):
    """Use observed maxima and reviewed estimates as signals, never true upper bounds."""
    ask = row.get('ask_eur')
    if ask is None or amount(ask) <= 0 or market.revision is None:
        return [], False
    ask = amount(ask)
    excluded = market.excluded(row)
    review = row.get('economic_review') or {}
    scenarios = review.get('scenarios') or []
    complete = (market.fresh and row.get('origin') in EU and proof(row.get('source'))
                and proof(row.get('listing_id')) and proof(review.get('proof'))
                and review.get('all_plausible_strategies_reviewed') is True
                and review.get('all_plausible_destinations_reviewed') is True
                and review.get('unknown_value_units') is False and bool(scenarios))
    # Cheap direct-match markers, even when complete route review is unavailable.
    if not scenarios and row.get('kind') in {'component', 'desktop'} and proof(row.get('match_proof')):
        unit = dict(row.get('match') or {}, kind=row['kind'], slot='direct', confirmed=True)
        if key(unit):
            scenarios = [dict(strategy='component' if unit['kind']=='component' else 'complete_pc',
                              country=c, units=[unit], minimum_outlay_eur=str(ask))
                         for c in sorted(market.countries(unit))]
    result, seen, supported = [], set(), set()
    for s in scenarios:
        identity = (s.get('strategy'), s.get('country'))
        if identity[0] not in STRATEGIES or identity[1] not in EU or identity in seen:
            raise ValueError('Unique valid strategy and destination required')
        seen.add(identity)
        outlay = amount(s.get('minimum_outlay_eur', str(ask)))
        if outlay < ask:
            raise ValueError('Scenario outlay below acquisition ask')
        units = s.get('units') or []
        slots = [str(u.get('slot') or '').strip().lower() for u in units]
        if '' in slots or len(set(slots)) != len(slots):
            raise ValueError('Unique physical resale slots required')
        for u in units:
            if u.get('confirmed') is True and key(u):
                supported.update((identity[0], c) for c in market.countries(u)
                                 if market.approximate.get(key(u), {}).get(c) or
                                 any(market.index.get(key(u), {}).get('by_country', {}).get(c, {}).get(t, {}).get('n')
                                     for t in ('paid', 'ask')))
        prices = [dict(slot=u['slot'], **market.prices(u, identity[1], excluded))
                  for u in units if u.get('confirmed') is True and key(u)]
        fully_priced = bool(units) and len(prices)==len(units) and all(p['highest_supported_eur'] is not None for p in prices)
        receipts = sum((amount(p['highest_supported_eur']) for p in prices
                        if p['highest_supported_eur'] is not None), Decimal(0))
        paid_complete = fully_priced and all(p['paid'] is not None for p in prices)
        # Direct/whole-system routes cannot substitute a different acquisition cohort.
        if identity[0] in {'component', 'complete_pc'}:
            expected = 'component' if identity[0]=='component' else 'desktop'
            acquisition = dict(row.get('match') or {}, kind=row.get('kind'))
            direct_ok = (row.get('kind') == expected and proof(row.get('match_proof')) and
                         len(units)==1 and key(acquisition) is not None and key(acquisition)==key(units[0]))
        else:
            direct_ok = ((identity[0]=='partout' and row.get('kind') in {'desktop','bundle'} and
                          all(u.get('kind')=='component' for u in units)) or
                         (identity[0]=='assembly' and len(units)==1 and units[0].get('kind')=='desktop'))
        eligible = (paid_complete and direct_ok and proof(s.get('proof')) and
                    not any(p['self_reference_withheld'] for p in prices))
        complete = complete and eligible
        result.append(dict(strategy=identity[0], country=identity[1], minimum_outlay_eur=str(outlay),
                           priced_units=prices, unpriced_slots=sorted(set(slots)-{p['slot'].strip().lower() for p in prices if p['highest_supported_eur'] is not None}),
                           highest_supported_receipts_eur=str(receipts) if fully_priced else None,
                           priced_subset_eur=str(receipts) if any(p['highest_supported_eur'] is not None for p in prices) else None,
                           paid_complete=paid_complete, review_eligible=eligible,
                           positive_gross_signal=receipts>outlay, review_proof=s.get('proof')))
    # Never defer because a country with usable evidence was omitted. Explicit reviewed
    # unavailable routes may be listed, but no implicit geography exclusion.
    unavailable = set()
    for r in review.get('unavailable_destinations', []):
        if r.get('strategy') not in STRATEGIES or r.get('country') not in EU or not proof(r.get('proof')):
            raise ValueError('Reviewed unavailable destination requires proof')
        unavailable.add((r['strategy'], r['country']))
    return result, bool(result) and complete and supported <= (seen | unavailable) and not (seen & unavailable)


def screen(row, market):
    for field in ('listing', 'url'):
        if not proof(row.get(field)):
            raise ValueError(f'Missing {field}')
    if stamp(row['observed_utc']) > market.cutoff:
        raise ValueError('Future acquisition observation')
    status = row.get('status', 'unresolved')
    kind = row.get('offer_type', 'unknown')
    if status not in STATES or kind not in OFFER_TYPES:
        raise ValueError('Invalid reviewed status or offer type')
    result = dict(listing=row['listing'], url=row['url'], observed_utc=row['observed_utc'],
                  decision='retain', reason='insufficient_or_potential_value', evidence=None,
                  valuation_revision=market.revision, markers=[])
    if status in {'fetch_failed', 'review_required'}:
        return dict(result, reason='unresolved_access_or_identity')
    if status in TERMINAL and proof(row.get('status_proof')):
        return dict(result, decision='archive', reason=status, evidence=row['status_proof'])
    if proof(row.get('offer_proof')):
        if (kind in {'wanted_only', 'non_offer'} and row.get('hardware_possible') is not True) or (kind=='irrelevant' and row.get('hardware_possible') is False):
            return dict(result, decision='exclude', reason=kind, evidence=row['offer_proof'])
    if status != 'active' or kind != 'hardware' or not proof(row.get('status_proof')):
        return result
    markers, complete = economic_signals(row, market)
    result['markers'] = markers
    if complete and not any(m['positive_gross_signal'] for m in markers):
        return dict(result, decision='deprioritize', reason='reviewed_scenarios_nonpositive',
                    evidence=row['economic_review']['proof'],
                    coverage_review={k: v for k, v in row['economic_review'].items() if k != 'scenarios'})
    if markers and not market.fresh:
        result['reason'] = 'valuation_freshness_unestablished'
    elif any(m['positive_gross_signal'] for m in markers):
        result['reason'] = 'potential_gross_value'
    return result


def triage(document, snapshot=None):
    market = MarketContext(snapshot, document)
    latest = {}
    count = 0
    for row in document['observations']:
        count += 1
        if not proof(row.get('listing')) or stamp(row['observed_utc']) > market.cutoff:
            raise ValueError('Invalid discovery identity or time')
        old = latest.get(row['listing'])
        if old is not None:
            delta = stamp(row['observed_utc']) - stamp(old['observed_utc'])
            if not delta and row != old:
                raise ValueError('Reconcile conflicting simultaneous observations')
            if delta.total_seconds() <= 0:
                continue
        latest[row['listing']] = row
    decisions = [screen(row, market) for _, row in sorted(latest.items())]
    counts = {d: sum(r['decision']==d for r in decisions) for d in ('retain','archive','exclude','deprioritize')}
    queue = [r for r in decisions if r['decision']=='retain']
    queue.sort(key=lambda r: r['reason']!='potential_gross_value')
    return dict(cutoff=document['cutoff'], valuation_revision=market.revision,
                valuation_age_seconds=market.age, valuation_freshness_established=market.fresh,
                observations=count, unique_reviewed_listing_ids=len(decisions), counts=counts,
                detail_queue=[r['listing'] for r in queue], decisions=decisions,
                scope='reviewed_input_only_not_market_coverage')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('valuation', type=Path, nargs='?')
    args = parser.parse_args()
    document = json.loads(args.input.read_text(encoding='utf-8-sig'))
    snapshot = json.loads(args.valuation.read_text(encoding='utf-8-sig')) if args.valuation else None
    print(json.dumps(triage(document, snapshot), indent=2))
