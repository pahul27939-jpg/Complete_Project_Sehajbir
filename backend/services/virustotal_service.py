import os
import asyncio
import logging

import httpx

logger = logging.getLogger(__name__)

VT_API_KEY = os.environ.get('VT_API_KEY')
if not VT_API_KEY:
    logger.warning('VT_API_KEY not configured - VirusTotal checks will be skipped')

BASE_URL = 'https://www.virustotal.com/api/v3/'


# Ensure headers do not contain None values
headers = {'x-apikey': VT_API_KEY} if VT_API_KEY else {}


async def submit_url(url: str) -> str:
    if not headers:
        raise ValueError("VT_API_KEY is not configured")
    data = {'url': url}
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(BASE_URL + 'urls', headers=headers, data=data)
        response.raise_for_status()
        return response.json()['data']['id']


async def get_analysis(analysis_id: str) -> dict:
    if not headers:
        raise ValueError("VT_API_KEY is not configured")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(BASE_URL + f'analyses/{analysis_id}', headers=headers)
        response.raise_for_status()
        return response.json()


async def scan(url: str) -> dict:
    analysis_id = await submit_url(url)

    # Poll for completion with reduced interval
    for _ in range(15):  # Reduced iterations to 15
        analysis = await get_analysis(analysis_id)
        status = analysis.get('data', {}).get('attributes', {}).get('status')
        if status == 'completed':
            break
        await asyncio.sleep(1)  # Reduced sleep interval to 1 second
    else:
        raise Exception('VirusTotal scan timeout')

    stats = analysis.get('data', {}).get('attributes', {}).get('stats', {})
    malicious = stats.get('malicious', 0)
    total = sum(stats.values())

    return {
        'malicious': malicious,
        'suspicious': stats.get('suspicious', 0),
        'harmless': stats.get('harmless', 0),
        'undetected': stats.get('undetected', 0),
        'total_engines': total,
        'scan_url': f'https://www.virustotal.com/gui/url/{analysis_id}/detection',
        'threat_names': [],
    }
