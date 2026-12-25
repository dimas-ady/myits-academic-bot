import requests

def fetch_response(session: str):
    headers = {
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36',
        'Accept': 'application/json',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://mia.its.ac.id/penilaian/',
    }
    cookies = {
        'myits_academics_session': session
    }

    response = requests.get(url='https://mia.its.ac.id/api/penilaian/transkrip/daftar-nilai',
        headers=headers, cookies=cookies)

    if(response.ok):
        return response.content
    else:
        return 0

def session_test(session: str):
    headers = {
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36',
        'Accept': 'application/json',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://mia.its.ac.id/penilaian/',
    }
    cookies = {
        'myits_academics_session': session
    }

    response = requests.get(url='https://mia.its.ac.id/api/penilaian/transkrip/daftar-nilai',
        headers=headers, cookies=cookies)

    return response.ok
