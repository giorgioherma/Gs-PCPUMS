"""Offline German eBay price diagnostic. No network or valuation."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from bs4 import BeautifulSoup


def extract(path):
    soup = BeautifulSoup(path.read_bytes(), 'html.parser')
    selected = soup.select_one('input[name="Angebotsformat"][checked]')
    fixed_filter = bool(selected and 'LH_BIN=1' in selected.get('value', ''))
    if selected:
        label = selected.find_parent('label')
        fixed_filter |= bool(label and 'Sofort-Kaufen' in label.get_text(' ', strip=True))
    rows = {}
    for card in soup.select('.su-item-card, .s-card'):
        title = card.select_one('.su-item-card__title, .s-card__title')
        price = card.select_one('.su-item-card__price, .s-card__price')
        if not title or not price:
            continue
        ident = None
        for a in card.select('a[href]'):
            u = urlsplit(a['href'])
            if u.hostname not in ('www.ebay.de', 'ebay.de'):
                continue
            m = re.search(r'/itm/(?:[^/]+/)?(\d{9,15})(?:/|$)', u.path)
            iid = parse_qs(u.query).get('iid', [''])[0]
            if m or (u.path.startswith('/p/') and re.fullmatch(r'\d{9,15}', iid)):
                ident = m.group(1) if m else iid
                break
        if not ident:
            continue
        text = card.get_text(' ', strip=True)
        raw = price.get_text(' ', strip=True)
        auction = bool(card.select_one('.su-bid-countdown, .s-card__time-left, .s-card__time-end') or re.search(r'\b\d+\s+Gebot(?:e)?\b', text, re.I))
        explicit = bool(re.search(r'\b(?:oder Preisvorschlag|Sofort-Kaufen)\b', text, re.I))
        match = re.fullmatch(r'(?:EUR|€)\s*(\d+(?:\.\d{3})*,\d{2})', raw)
        amount = float(match.group(1).replace('.', '').replace(',', '.')) if match else None
        kind = 'auction' if auction else 'fixed_price' if fixed_filter or explicit else 'unconfirmed_price'
        row = dict(listing_id=ident, title=title.get_text(' ', strip=True), url='https://www.ebay.de/itm/'+ident, price=amount if kind=='fixed_price' else None, displayed_amount=amount, currency='EUR' if amount is not None else None, offer_kind=kind, raw_price=raw)
        if ident not in rows:
            rows[ident] = row
    return fixed_filter, list(rows.values())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('html', nargs='?', default='ebay-test.htm', type=Path)
    a = p.parse_args()
    fixed, rows = extract(a.html)
    print('Buy It Now filter confirmed:', fixed)
    print('Listings:', len(rows))
    print('Displayed numeric prices:', sum(r['displayed_amount'] is not None for r in rows))
    print('Confirmed fixed prices:', sum(r['price'] is not None for r in rows))
    print('Auctions excluded:', sum(r['offer_kind']=='auction' for r in rows))
    print('Unconfirmed purchase mode:', sum(r['offer_kind']=='unconfirmed_price' for r in rows))
    print(json.dumps(rows[:5], indent=2, ensure_ascii=True))

if __name__ == '__main__':
    main()
