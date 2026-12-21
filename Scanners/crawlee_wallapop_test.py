"""Bounded Wallapop browser acquisition pilot; no direct API replay."""
import argparse
import asyncio
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from crawlee import ConcurrencySettings, Request
from crawlee.crawlers import PlaywrightCrawler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REQUEST_DELAY = 15
DOMAINS = {'es': 'es.wallapop.com', 'it': 'it.wallapop.com', 'pt': 'pt.wallapop.com'}
CATEGORIES = ('10309', '10304')

def extract(payload):
    items = payload['data']['section']['items']
    return list({str(x['id']): x for x in items if isinstance(x, dict) and x.get('id')}.values())

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

async def main():
    p = argparse.ArgumentParser()
    p.add_argument('--headless', action='store_true')
    p.add_argument('--countries', default='es,it,pt')
    args = p.parse_args()
    countries = list(dict.fromkeys(args.countries.split(',')))
    if any(c not in DOMAINS for c in countries):
        p.error('Countries must be es,it,pt')
    sources = {f'wallapop_{c}_{cat}': f'https://{DOMAINS[c]}/search?category_id=24200&subcategory_ids={cat}&order_by=newest' for c in countries for cat in CATEGORIES}
    out = PROJECT_ROOT / 'wallapop_snapshots' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    results, ids = [], {}
    last_finished = None
    stopped = False
    crawler = PlaywrightCrawler(headless=args.headless, max_requests_per_crawl=len(sources), max_request_retries=0, concurrency_settings=ConcurrencySettings(min_concurrency=1,max_concurrency=1,desired_concurrency=1))

    @crawler.pre_navigation_hook
    async def prepare(context):
        if stopped:
            raise RuntimeError('Pilot stopped after restriction or challenge')
        if last_finished is not None:
            await asyncio.sleep(max(0, REQUEST_DELAY - (time.monotonic()-last_finished)))
        context.request.user_data['started'] = time.monotonic()
        responses = []
        context.page.on('response', lambda r: responses.append(r) if urlsplit(r.url).hostname == 'api.wallapop.com' and (urlsplit(r.url).path in ('/api/v3/search/section','/api/v3/user-consents')) else None)
        captured[context.request.user_data['source']] = responses

    captured = {}
    @crawler.router.default_handler
    async def handler(context):
        nonlocal last_finished, stopped
        source = context.request.user_data['source']
        page = context.page
        status = context.response.status if context.response else None
        result = {'source':source,'requested_url':context.request.url,'http_status':status,'listing_count':0}
        listings = []
        try:
            deadline = time.monotonic()+35
            consent_clicked = False
            outcome = 'NO_PAYLOAD'
            while True:
                title = (await page.title()).lower()
                body = (await page.locator('body').inner_text(timeout=5000)).lower()
                responses = captured[source]
                if status in (401,403,429) or any(r.status in (401,403,429) for r in responses):
                    outcome = 'RESTRICTED'; stopped = True; break
                if any(m in title for m in ('captcha','access denied','just a moment')) or any(m in body for m in ('verify you are human','confirm you are human','access denied','verifica que eres humano','verifica di essere umano')):
                    outcome = 'CHALLENGE'; stopped = True; break
                if status != 200:
                    outcome = 'HTTP_ERROR'; break
                # Only explicit reject/essential consent actions, including CMP frames.
                for frame in page.frames:
                    for label in ('Reject all','Reject all cookies','Only necessary','Reject optional cookies','Rechazar todo','Rechazar todas','Solo necesarias','Rifiuta tutto','Rifiuta tutti','Solo necessari','Rejeitar tudo','Rejeitar todos','Apenas necessários'):
                        button = frame.get_by_role('button', name=label, exact=True).first
                        if not consent_clicked and await button.is_visible():
                            await button.click(timeout=3000)
                            consent_clicked = True
                            break
                matching = [r for r in responses if r.request.method == 'GET' and urlsplit(r.url).path == '/api/v3/search/section' and parse_qs(urlsplit(r.url).query).get('subcategory_ids') == [source.rsplit('_',1)[1]] and r.status == 200]
                if matching:
                    response = matching[0]
                    payload = await response.json()
                    write(out / f'{source}.payload.json', payload)
                    listings = extract(payload)
                    result['search_parameters'] = parse_qs(urlsplit(response.url).query)
                    outcome = 'PASS' if listings else 'EMPTY_PAYLOAD'
                    break
                if time.monotonic() >= deadline: break
                await asyncio.sleep(0.5)
            result['outcome'] = outcome
            result['consent_clicked'] = consent_clicked
            result['consent_responses'] = [r.status for r in captured[source] if urlsplit(r.url).path.endswith('/user-consents') and r.request.method == 'POST']
            result['final_url'] = page.url
            html = await page.content()
            (out / f'{source}.html').write_text(html, encoding='utf-8')
            result['html_bytes'] = len(html.encode('utf-8'))
        except Exception as exc:
            result.update(outcome='FAILED',error=str(exc)); listings=[]
        finally:
            last_finished = time.monotonic()
        result['listing_count'] = len(listings)
        result['countries'] = dict(Counter((x.get('location') or {}).get('country_code','UNKNOWN') for x in listings))
        result['priced_count'] = sum((x.get('price') or {}).get('amount') is not None for x in listings)
        result['elapsed_seconds'] = round(time.monotonic()-context.request.user_data['started'],2)
        ids[source] = {str(x['id']) for x in listings}
        write(out / f'{source}.json', {**result,'listings':listings})
        results.append(result); print(json.dumps(result,ensure_ascii=False,indent=2))
        if stopped: await crawler.stop()

    @crawler.failed_request_handler
    async def failed(context,error):
        nonlocal last_finished
        last_finished = time.monotonic()
        result = {'source':context.request.user_data['source'],'outcome':'FAILED','listing_count':0,'error':str(error)}
        results.append(result); write(out / f"{result['source']}.json",result)

    # Separate runs are unnecessary: all six are bounded within one crawl.
    await crawler.run([Request.from_url(url,user_data={'source':source}) for source,url in sources.items()])
    overlap=[]
    for i,a in enumerate(ids):
        for b in list(ids)[i+1:]:
            if a.rsplit('_',1)[1] == b.rsplit('_',1)[1]:
                union=ids[a]|ids[b]
                overlap.append({'a':a,'b':b,'shared':len(ids[a]&ids[b]),'union':len(union),'jaccard':round(len(ids[a]&ids[b])/len(union),3) if union else None})
    summary={'sources_requested':len(sources),'sources_reported':len(results),'stopped':stopped,'total_listings':sum(r['listing_count'] for r in results),'unique_listings':len(set().union(*ids.values())),'overlap':overlap,'results':results}
    write(out/'summary.json',summary); print(json.dumps(summary,ensure_ascii=False,indent=2)); print(f'Snapshots: {out}')

if __name__ == '__main__':
    asyncio.run(main())
