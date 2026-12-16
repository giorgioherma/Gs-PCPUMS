"""Owner-selected recurring acquisition scope (not a transport or valuation feed).

Preserve the complete research roster and existing adapters. The hourly
opportunity job must select only marketplace/classifieds offers, not forum
topic streams. No research state or access gate is promoted by this module.
"""
from eu_sources import load

# General discussion-board/thread integrations rather than dedicated listing
# catalogs. Dedicated classifieds sections (e.g. Insomnia and Tweakers)
# remain candidates; their separate access and extraction gates still apply.
FORUM_ONLY = frozenset({
    "bug-hr", "computerbase", "hardware-fr", "hardware-upgrade",
    "hardwareluxx", "hinnavaatlus", "htcmania", "slo-tech",
    "sweclockers", "techbbs", "toms-hardware-it", "zwame",
})

OWNER_DEFERRED = frozenset({"alo-bg", "rakuten-fr", "tradera", "zoll-auktion"})

POLL_INTERVAL_SECONDS = 3600


def marketplace_ids():
    """Target roster, never a list of qualified or enabled live transports."""
    profiles, _ = load()
    return tuple(sorted(set(profiles) - FORUM_ONLY - OWNER_DEFERRED))


def diagnostic_candidates():
    """Marketplace subset of existing executable diagnostics; no new gates."""
    from acquisition_dispatch import sources
    return tuple(sorted(set(marketplace_ids()) & set(sources())))


def scope(source):
    """Describe intended recurring role, not access or activation status."""
    if source not in load()[0]:
        raise ValueError("Unknown source")
    if source in FORUM_ONLY:
        return "forum_skipped"
    if source in OWNER_DEFERRED:
        return "owner_deferred"
    return "hourly_first_sighting_only"
