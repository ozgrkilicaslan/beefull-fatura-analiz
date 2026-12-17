"""İsteğe bağlı, yalnızca yapılandırılmış GitHub Contents API yazımı."""
import base64
import requests

def sync_file(path, content, config):
    if not config or not all(config.get(x) for x in ('token','repo','branch')):
        return False
    url = f"https://api.github.com/repos/{config['repo']}/contents/{path}"
    headers = {'Authorization': 'Bearer '+config['token'], 'Accept':'application/vnd.github+json'}
    response = requests.get(url, headers=headers, params={'ref':config['branch']}, timeout=15)
    if response.status_code not in (200,404): response.raise_for_status()
    payload = {'message':f'Update {path}', 'content':base64.b64encode(content).decode(), 'branch':config['branch']}
    if response.status_code == 200: payload['sha'] = response.json()['sha']
    result = requests.put(url, headers=headers, json=payload, timeout=15)
    result.raise_for_status()
    return True
