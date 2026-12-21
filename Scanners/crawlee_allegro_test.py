"""Bounded Allegro pilot: normal browser navigation, embedded listing JSON."""
import argparse
import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from bs4 import BeautifulSoup
from crawlee import ConcurrencySettings, Request
from crawlee.crawlers import PlaywrightCrawler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCES = {'allegro_pl_486': 'https://allegro.pl/kategoria/komputery-stacjonarne-486?order=n',
           'allegro_pl_4226': 'https://allegro.pl/kategoria/podzespoly-komputerowe-4226?order=n',
           'allegrolokalnie_pl_486': 'https://allegrolokalnie.pl/oferty/komputery/komputery-stacjonarne-486?sort=startingTime-desc',
           'allegrolokalnie_pl_4226': 'https://allegrolokalnie.pl/oferty/komputery/podzespoly-komputerowe-4226?sort=startingTime-desc'}

def extract(html, base_url="https://allegro.pl"):
    soup = BeautifulSoup(html, 'html.parser')
    for script in soup.select('script[type="application/json"]'):
        if '__listing_StoreState' not in script.text:
            continue
        try:
            state = json.loads(script.text)['__listing_StoreState']
        except (ValueError, KeyError, TypeError):
            continue
        items = state['items']
        records = {}
        for item in items['elements']:
            oid = item.get('offerId')
            if not oid:
                continue
            price = (item.get('price') or {}).get('mainPrice') or {}
            title = item.get('title') or {}
            records[str(oid)] = {'id': str(oid), 'product_id': item.get('id'),
                'title': title.get('text') if isinstance(title, dict) else title,
                'price': price.get('amount'), 'currency': price.get('currency'),
                'url': base_url + '/oferta/' + str(oid),
                'raw': item}
        return {'marketplace': state.get('marketplaceId'), 'order': items.get('order'),
                'page_url': items.get('pageUrl'), 'listings': list(records.values())}
    return {'marketplace': None, 'order': None, 'listings': []}

def extract_lokalnie(html, base_url):
    # Discovery only: preserve embedded JSON and observed offer links for offline inspection.
    from urllib.parse import urljoin
    soup = BeautifulSoup(html, 'html.parser')
    records = {}
    for link in soup.select('a[href]'):
        url = urljoin(base_url, link['href'])
        parts = urlsplit(url)
        if parts.hostname != 'allegrolokalnie.pl' or not parts.path.startswith('/oferta/'):
            continue
        key = parts.path.rstrip('/')
        if key not in records:
            records[key] = {'id': None, 'url': url, 'title': link.get_text(' ', strip=True) or link.get('aria-label'), 'price': None, 'currency': None}
    embedded = [tag.get_text() for tag in soup.select('script[type="application/json"], script#__NEXT_DATA__')]
    return {'marketplace': 'allegrolokalnie', 'order': None, 'listings': list(records.values()), 'embedded_json': embedded, 'identity_verified': False}

async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--market', choices=['all', 'allegro', 'lokalnie'], default='all')
    args = parser.parse_args()
    selected = {k:v for k,v in SOURCES.items() if args.market == 'all' or k.startswith('allegro_pl_' if args.market == 'allegro' else 'allegrolokalnie_')}
    run = PROJECT_ROOT / 'allegro_snapshots' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    run.mkdir(parents=True)
    results = []
    last_attempt = None
    last_finished = None
    stopped = False
    crawler = PlaywrightCrawler(headless=args.headless, max_requests_per_crawl=len(selected),
        max_request_retries=0, concurrency_settings=ConcurrencySettings(min_concurrency=1,max_concurrency=1,desired_concurrency=1))

    @crawler.pre_navigation_hook
    async def pace(ctx):
        nonlocal last_attempt

        if last_attempt is not None:
            await asyncio.sleep(
                max(0, 15 - (time.monotonic() - last_attempt))
            )

        last_attempt = time.monotonic()
        ctx.request.user_data['started'] = last_attempt

    async def restricted(page):
        title = (await page.title()).lower()
        body = (await page.locator('body').inner_text(timeout=5000)).lower()
        return any(x in title for x in ('captcha','access denied','just a moment')) or any(x in body for x in ('verify you are human','confirm you are human','access denied','potwierdź, że jesteś człowiekiem','nie jesteś robotem')) or await page.locator('iframe[src*="captcha-delivery.com"], iframe[src*="recaptcha"], iframe[src*="hcaptcha"]').count() > 0

    @crawler.router.default_handler
    async def handler(ctx):
        nonlocal last_finished, stopped
        source = ctx.request.user_data['source']
        page = ctx.page
        status = ctx.response.status if ctx.response else None
        result = {'source':source,'requested_url':ctx.request.url,'http_status':status,'listing_count':0,'consent_clicked':False}
        try:
            if status in (401,403,429) or await restricted(page):
                result['outcome']='RESTRICTED' if status in (401,403,429) else 'CHALLENGE'
                stopped=True
                crawler.stop()
            elif status != 200:
                result['outcome']='HTTP_ERROR'
            else:
                reject = page.get_by_role('button',name='Nie zgadzam się',exact=True)
                try:
                    await reject.wait_for(state='visible',timeout=4000)
                    await reject.click(timeout=4000)
                    await reject.wait_for(state='hidden',timeout=4000)
                    result['consent_clicked']=True
                except Exception:
                    if await reject.is_visible():
                        result['outcome']='POPUP_UNRESOLVED'
                if await restricted(page):
                    result['outcome']='CHALLENGE'; stopped=True; crawler.stop()
            html=await page.content()
            (run/f'{source}.html').write_text(html,encoding='utf-8')
            if 'outcome' not in result:
                data=extract(html, "https://" + urlsplit(page.url).netloc)
                if source.startswith("allegrolokalnie_") and not data["listings"]:
                    data=extract_lokalnie(html, page.url)
                listings=data['listings']
                result.update(order=data['order'],marketplace=data['marketplace'],listing_count=len(listings),priced_count=sum(x['price'] is not None for x in listings))
                result['outcome']='PASS' if listings and data['order']==('startingTime-desc' if source.startswith('allegrolokalnie_') else 'n') else ('SORT_UNVERIFIED' if listings else 'NO_LISTINGS')
                if data.get('identity_verified') is False and listings:
                    result['outcome']='DISCOVERY_ONLY'
                (run/f'{source}.payload.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
            result.update(final_url=page.url,html_bytes=len(html.encode('utf-8')))
        except Exception as exc:
            result.update(outcome='FAILED',error=str(exc))
        finally:
            last_finished=time.monotonic()
            result['elapsed_seconds']=round(last_finished-ctx.request.user_data.get('started',last_finished),2)
            results.append(result)
            (run/f'{source}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps(result,ensure_ascii=False,indent=2))

    @crawler.failed_request_handler
    async def failed(ctx,error):
        nonlocal last_finished, stopped
        last_finished=time.monotonic()
        # Fail closed when navigation fails before the response reaches the handler.
        stopped=True
        crawler.stop()
        results.append({'source':ctx.request.user_data['source'],'outcome':'FAILED','listing_count':0,'error':str(error)})

    await crawler.run([Request.from_url(url,user_data={'source':source}) for source,url in selected.items()])
    summary={'sources_requested':len(selected),'sources_reported':len(results),'stopped':stopped,'total_listings':sum(r['listing_count'] for r in results),'results':results}
    (run/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2)); print(f'Snapshots: {run}')

if __name__=='__main__':
    asyncio.run(main())
