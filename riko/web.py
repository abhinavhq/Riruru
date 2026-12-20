"""Explicit web requests from the user's text or microphone transcript."""
import http.client
import ipaddress
import os
import re
import shutil
import socket
import ssl
import subprocess
import webbrowser
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit
from xml.etree import ElementTree

import requests

_ENGINES = {
    'google': ('https://www.google.com/search', 'q'),
    'bing': ('https://www.bing.com/search', 'q'),
    'duckduckgo': ('https://duckduckgo.com/', 'q'),
    'yahoo': ('https://search.yahoo.com/search', 'p'),
    'brave search': ('https://search.brave.com/search', 'q'),
}
_BROWSERS = {
    'chrome': ('chrome.exe', 'Google/Chrome/Application/chrome.exe'),
    'edge': ('msedge.exe', 'Microsoft/Edge/Application/msedge.exe'),
    'firefox': ('firefox.exe', 'Mozilla Firefox/firefox.exe'),
    'brave': ('brave.exe', 'BraveSoftware/Brave-Browser/Application/brave.exe'),
    'opera': ('opera.exe', 'Programs/Opera/opera.exe'),
    'opera gx': ('opera.exe', 'Programs/Opera GX/opera.exe'),
    'vivaldi': ('vivaldi.exe', 'Vivaldi/Application/vivaldi.exe'),
    'chromium': ('chrome.exe', 'Chromium/Application/chrome.exe'),
}
_BROWSER_ALIASES = {'google chrome': 'chrome', 'microsoft edge': 'edge', 'mozilla firefox': 'firefox',
                    'brave browser': 'brave', 'brain browser': 'brave', 'brave loves': 'brave',
                    'play browser': 'brave', 'opera browser': 'opera', 'browser': 'default',
                    'my browser': 'default', 'default browser': 'default'}
_ENGINE_ALIASES = {'duck duck go': 'duckduckgo', 'brave': 'brave search'}
_SITES = {
    'youtube': 'www.youtube.com', 'you tube': 'www.youtube.com', 'home tube': 'www.youtube.com',
    'youtube home': 'www.youtube.com', 'youtube home cube': 'www.youtube.com',
    'youtube music': 'music.youtube.com', 'google': 'www.google.com', 'gmail': 'mail.google.com',
    'github': 'github.com', 'git hub': 'github.com', 'wikipedia': 'www.wikipedia.org',
    'reddit': 'www.reddit.com', 'instagram': 'www.instagram.com', 'facebook': 'www.facebook.com',
    'netflix': 'www.netflix.com', 'crunchyroll': 'www.crunchyroll.com', 'amazon': 'www.amazon.com',
    'spotify': 'open.spotify.com',
    'discord': 'discord.com', 'twitch': 'www.twitch.tv', 'steam': 'store.steampowered.com',
    'roblox': 'www.roblox.com', 'whatsapp web': 'web.whatsapp.com', 'telegram web': 'web.telegram.org',
    'x': 'x.com', 'twitter': 'x.com', 'google maps': 'maps.google.com',
    'google drive': 'drive.google.com', 'prime video': 'www.primevideo.com',
    'chatgpt': 'chatgpt.com',
    'chat gpt': 'chatgpt.com', 'linkedin': 'www.linkedin.com', 'bing': 'www.bing.com',
    'duckduckgo': 'duckduckgo.com', 'duck duck go': 'duckduckgo.com', 'yahoo': 'www.yahoo.com',
}
_HTML_SEARCH = 'https://html.duckduckgo.com/html/'
_last_results = []
last_search_query = None
_ORDINALS = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5,
             'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5}
_URL = re.compile(r'https?://[^\s<>]+|(?:[\w-]+\.)+[a-z]{2,}(?::\d+)?(?:[/?#][^\s<>]*)?', re.I)
_OPEN_ACTIONS = {'open', 'go to', 'visit', 'click on'}
_preferred_browser = 'default'


def spoken_query(text):
    """Correct a known title misheard in the user's voice log."""
    return re.sub(r'\b(?:band[ -]*10|benten|ben ten)\b', 'Ben 10', text, flags=re.I)
_COMMAND = re.compile(
    r"^(?:(?:can|could|would) you\s+|please\s+)?"
    r"(search(?: the (?:web|internet))?(?: for)?|look up|google|research|news (?:about|on)|"
    r"price check|compare|open|go to|visit|click on|"
    r"scrape|extract(?: the)? text from|read|summarize)\s+(.+)$", re.I
)


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = []
        self.text = []
        self.links = []
        self.link = None
        self.breaks = {'p', 'li', 'br', 'article', 'section', 'div', 'tr', 'h1', 'h2', 'h3'}

    def handle_starttag(self, tag, attrs):
        if tag in {'script', 'style', 'noscript', 'svg', 'template'}:
            self.hidden.append(tag)
        if self.hidden:
            return
        if tag in self.breaks:
            self.text.append('\n')
        attrs = dict(attrs)
        if tag == 'a' and 'result__a' in attrs.get('class', '').split():
            self.link = (attrs.get('href', ''), [])

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
            return
        if tag == 'a' and self.link:
            href, title = self.link
            self.links.append((' '.join(''.join(title).split()), href))
            self.link = None
        if tag in self.breaks:
            self.text.append('\n')

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)
            if self.link:
                self.link[1].append(data)


def _search_url(engine, query):
    base, parameter = _ENGINES.get(engine, _ENGINES['google'])
    return base + '?' + urlencode({parameter: query})


def _browser_path(browser):
    if browser not in _BROWSERS:
        return _registered_browsers().get(browser)
    executable, relative = _BROWSERS[browser]
    if os.name == 'nt':
        import winreg

        for root in ('LOCALAPPDATA', 'PROGRAMFILES', 'PROGRAMFILES(X86)'):
            folder = os.environ.get(root)
            if folder and (path := Path(folder) / relative).is_file():
                return str(path)
        # Chrome/Chromium and Opera/Opera GX share executable names.
        if browser in {'opera gx', 'chromium'}:
            return None
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                path, _ = _registered_app(winreg, hive, executable)
                if Path(path).is_file():
                    return path
            except OSError:
                pass
        if path := _registered_browsers().get(browser):
            return path
    return shutil.which(executable if os.name == 'nt' else {
        'chrome': 'google-chrome', 'edge': 'microsoft-edge', 'brave': 'brave-browser',
    }.get(browser, browser))


def _registered_app(winreg, hive, executable):
    with winreg.OpenKey(hive, r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths' + '\\' + executable) as key:
        return winreg.QueryValueEx(key, '')


@lru_cache(maxsize=1)
def _registered_browsers():
    """Discover additional Windows browser names without running registry command strings."""
    found = {}
    if os.name != 'nt':
        return found
    import winreg

    clients = r'SOFTWARE\Clients\StartMenuInternet'
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive, clients) as root:
                for index in range(winreg.QueryInfoKey(root)[0]):
                    entry = winreg.EnumKey(root, index)
                    try:
                        with winreg.OpenKey(root, entry) as key:
                            name = winreg.QueryValueEx(key, '')[0].casefold()
                            with winreg.OpenKey(key, r'shell\open\command') as command:
                                value = winreg.QueryValueEx(command, '')[0]
                        executable = re.match(r'^\s*(?:"([^"]+\.exe)"|([^"]+?\.exe)(?=\s|$))', value, re.I)
                        if executable:
                            path = Path(os.path.expandvars(executable[1] or executable[2]))
                            if path.is_absolute() and path.is_file():
                                found[_BROWSER_ALIASES.get(name, name)] = str(path)
                    except (OSError, AttributeError, TypeError):
                        continue
        except OSError:
            continue
    return found


def _open_in(browser, url=None):
    label = 'your default browser' if browser == 'default' else browser.title()
    try:
        if browser == 'default':
            if not webbrowser.open_new_tab(url or 'about:blank'):
                raise OSError('No default browser.')
        else:
            path = _browser_path(browser)
            if not path:
                return f"I couldn't find {label}, senpai. Say 'in my browser' to use your default."
            subprocess.Popen([path, url] if url else [path], shell=False)
    except OSError:
        if url:
            print(f'Website: {url}')
        return f"I couldn't open {label}, senpai."
    from riko import youtube

    youtube.in_context = False
    return f"Opened {label}, senpai."


def _url(text, *, open_only=False):
    text = text.strip().rstrip('.,?!')
    text = re.sub(r'\s+dot\s+', '.', text, flags=re.I)
    if not _URL.fullmatch(text) or '\\' in text or any(c in text for c in '"\'') or any(c.isspace() for c in text):
        raise ValueError('Say a full public website address, like example.com.')
    parts = urlsplit(text if '://' in text else 'https://' + text)
    port = parts.port
    if (not parts.hostname or parts.username is not None or parts.password is not None
            or parts.scheme.lower() not in {'http', 'https'}
            or (not open_only and port not in (None, 80, 443))):
        raise ValueError('Use an HTTP or HTTPS website address.')
    return parts


def _public_addresses(parts):
    addresses = socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == 'https' else 80),
                                   type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(entry[4][0]).is_global for entry in addresses):
        raise ValueError('Use an address on the public internet.')
    return addresses


def _read_page(url):
    for _ in range(4):
        parts = _url(url)
        addresses = _public_addresses(parts)
        kind = http.client.HTTPSConnection if parts.scheme == 'https' else http.client.HTTPConnection
        options = {}
        if parts.scheme == 'https':
            context = ssl.create_default_context()
            context.load_verify_locations(cafile=requests.certs.where())
            options['context'] = context
        conn = kind(parts.hostname, parts.port, timeout=5, **options)
        # Connect to the validated addresses. Keep the original hostname for TLS and Host.
        def connect(_address, timeout, _source):
            for family, socktype, proto, _, address in addresses:
                peer = socket.socket(family, socktype, proto)
                peer.settimeout(timeout)
                try:
                    peer.connect(address)
                    return peer
                except OSError:
                    peer.close()
            raise OSError('Could not connect to the website.')
        conn._create_connection = connect
        try:
            path = parts.path or '/'
            if parts.query:
                path += '?' + parts.query
            conn.request('GET', path, headers={'User-Agent': 'Riruru/1.0', 'Accept': 'text/html,text/plain'})
            res = conn.getresponse()
            if res.status in {301, 302, 303, 307, 308} and res.getheader('Location'):
                url = urljoin(url, res.getheader('Location'))
                continue
            if res.status != 200:
                raise ValueError(f'The website returned HTTP {res.status}.')
            content_type = res.headers.get_content_type()
            if content_type not in {'text/html', 'text/plain', 'application/xhtml+xml'}:
                raise ValueError('This URL does not return a text or HTML page.')
            body = res.read(750_000).decode(res.headers.get_content_charset() or 'utf-8', errors='replace')
            if content_type != 'text/plain':
                parser = _Page()
                parser.feed(body)
                body = ''.join(parser.text)
            text = '\n'.join(line for row in body.splitlines() if (line := ' '.join(row.split())))
            if not text:
                raise ValueError('I found no readable text on that page.')
            return parts.geturl(), text
        finally:
            conn.close()
    raise ValueError('The website redirected too many times.')


def _search(query):
    try:
        response = requests.get('https://www.bing.com/search', params={'format': 'rss', 'q': query}, timeout=5)
        response.raise_for_status()
        results = []
        for item in ElementTree.fromstring(response.content).findall('./channel/item')[:5]:
            title = item.findtext('title') or ''
            url = item.findtext('link') or ''
            if title and url.startswith(('https://', 'http://')):
                results.append((title, url, item.findtext('description') or ''))
        if results:
            return results
    except (requests.RequestException, ElementTree.ParseError):
        pass
    response = requests.get(_HTML_SEARCH, params={'q': query}, timeout=7,
                            headers={'User-Agent': 'Mozilla/5.0'})
    response.raise_for_status()
    parser = _Page()
    parser.feed(response.text)
    results = []
    for title, href in parser.links:
        url = urljoin(_HTML_SEARCH, href)
        url = parse_qs(urlsplit(url).query).get('uddg', [url])[0]
        if title and url.startswith(('http://', 'https://')):
            results.append((title, url, ''))
    return results[:5]


def reply(user_text, summarize):
    """Return a spoken web response, or None to continue normal chat."""
    global _preferred_browser, last_search_query
    request = re.sub(r'^now[ ,]+', '', user_text.strip(), flags=re.I).rstrip(' .!?')
    compound = re.fullmatch(
        r"(?:open|launch) (chrome|brave|edge|firefox|opera|vivaldi)(?: browser)? and "
        r"(search(?: for)?|open) (.+)", request, re.I)
    if compound:
        return reply(f"{compound[2]} {compound[3]} in {compound[1]}", summarize)
    mode = re.fullmatch(r"(?:research|compare|price search|news search) (.+)", request, re.I)
    if mode:
        return reply("search for " + request, summarize)
    if not re.match(r'^(?:please )?use\s', request, re.I) and not _COMMAND.match(request) and not any(
        request.casefold().startswith(site + separator)
        for site in _SITES for separator in (' in ', ' on ', ', ', ' and ', ' one ')
    ):
        return None
    browsers = _BROWSERS.keys() | _registered_browsers().keys()
    selectors = sorted(browsers | _BROWSER_ALIASES.keys() | _ENGINES.keys() | _ENGINE_ALIASES.keys(),
                       key=len, reverse=True)
    pattern = '|'.join(map(re.escape, selectors))
    suffix_pattern = re.compile(r'(?:,\s*|\s+)(in|on|with|using|and|one)\s+(?:the )?(' + pattern + r')$', re.I)
    implicit = suffix_pattern.search(request)
    if implicit and request[:implicit.start()].strip().casefold() in _SITES:
        request = 'open ' + request
    browser = None
    engine = None
    prefix = re.match(r'^(?:please )?use (?:the )?(' + pattern + r') to\s+', request, re.I)
    if prefix:
        choice = prefix[1].casefold()
        named_engine = _ENGINE_ALIASES.get(choice, choice)
        if named_engine in _ENGINES and choice not in browsers:
            engine = named_engine
        else:
            browser = _BROWSER_ALIASES.get(choice, choice)
        request = request[prefix.end():]
    command = _COMMAND.match(request)
    if not command:
        return None
    action, target = command.groups()
    action = action.lower()
    target = target.removesuffix('?').removesuffix('.').strip()
    if action == 'search':
        selected = re.fullmatch(r'(google|bing|duckduckgo|duck duck go|yahoo|brave search) for (.+)', target, re.I)
        if selected:
            choice = selected[1].casefold()
            engine = _ENGINE_ALIASES.get(choice, choice)
            target = selected[2]
    if not target:
        return None
    if action not in {'read', 'summarize', 'scrape'} and not action.startswith('extract'):
        while destination := suffix_pattern.search(target):
            preposition, choice = (part.casefold() for part in destination.groups())
            browser_name = _BROWSER_ALIASES.get(choice, choice)
            engine_name = _ENGINE_ALIASES.get(choice, choice)
            if engine_name in _ENGINES and action not in _OPEN_ACTIONS and (preposition == 'on' or browser_name not in browsers):
                engine = engine or engine_name
            elif browser_name in browsers or browser_name == 'default':
                browser = browser or browser_name
            else:
                break
            target = target[:destination.start()].strip()
    if action in _OPEN_ACTIONS or action in {'read', 'summarize', 'scrape'} or action.startswith('extract'):
        result = re.fullmatch(r'(?:the )?(?:(?:result|link) (\d+|[a-z]+)|(first|second|third|fourth|fifth) (?:result|link))',
                              target.lower())
        if result:
            number = result[1] or result[2]
            index = int(number) if number.isdigit() else _ORDINALS.get(number, 0)
            if not 1 <= index <= len(_last_results):
                return 'That result is unavailable, senpai. Try a new search first.'
            target = _last_results[index - 1][1]
    if action.startswith(('search', 'look up', 'google', 'research', 'news ', 'price check', 'compare')):
        suffix = {'research': ' research sources', 'price check': ' price', 'compare': ' comparison'}
        target = spoken_query(target)
        last_search_query = target
        query = target + (' latest news' if action.startswith('news ') else suffix.get(action, ''))
        if browser or engine or action == 'google':
            engine = engine or 'google'
            selected_browser = browser or _preferred_browser
            opened = _open_in(selected_browser, _search_url(engine, query))
            if opened.startswith('Opened'):
                if browser:
                    _preferred_browser = browser
                try:
                    _last_results[:] = _search(query)
                except requests.RequestException:
                    _last_results.clear()
                if _last_results:
                    from riko import runtime
                    runtime.message('source', '\n'.join(
                        f'{i}. {title}\n{url}' for i, (title, url, _) in enumerate(_last_results, 1)))
                    for i, (title, url, _) in enumerate(_last_results, 1):
                        print(f'{i}. {title}\n   {url}')
                label = 'your browser' if selected_browser == 'default' else selected_browser.title()
                return (f'Opened a search for {target} in {label}, senpai. '
                        + ('I listed results in the terminal; say open first result.' if _last_results
                           else 'I could not retrieve a result list to open by number.'))
            return opened
        results_url = _search_url('bing', query)
        try:
            results = _search(query)
        except requests.RequestException:
            results = []
        _last_results[:] = results
        if not results:
            print(f"Search results: {results_url}")
            return "I couldn't retrieve the results, senpai. I printed a search link for you."
        print('\nWeb results')
        from riko import runtime
        runtime.message("source", "\n".join(f"{i}. {title}\n{url}" for i, (title, url, _) in enumerate(results, 1)))
        for i, (title, url, _) in enumerate(results, 1):
            print(f'{i}. {title}\n   {url}')
        if any(snippet for _, _, snippet in results):
            snippets = '\n'.join(f'{title}: {snippet}' for title, _, snippet in results)
            return summarize(f'Search question: {target}\nSearch results:\n{snippets[:6500]}')
        if len(results) == 1:
            return f'I found one result, senpai. It is {results[0][0]}.'
        return f'I found {len(results)} results, senpai. The first is {results[0][0]}.'
    if action in _OPEN_ACTIONS:
        name = ' '.join(target.casefold().split()).removeprefix('the ')
        named_browser = _BROWSER_ALIASES.get(name, name)
        if named_browser == 'default' or named_browser in browsers:
            result = _open_in(named_browser)
            if result.startswith('Opened'):
                _preferred_browser = named_browser
            return result
        site = _SITES.get(name)
        try:
            parts = _url(site or target, open_only=True)
        except ValueError:
            if any(c in target for c in '/:\\'):
                return 'I did not recognize that website address, senpai.'
            last_search_query = spoken_query(target)
            outcome = _open_in(browser or _preferred_browser, _search_url('google', last_search_query))
            if outcome.startswith('Opened'):
                return f"I opened results for {last_search_query}, senpai. I couldn't identify its website by name."
            return outcome
        selected = browser or _preferred_browser
        from riko import youtube

        try:
            result = youtube.open_window(selected, parts.geturl()) or _open_in(selected, parts.geturl())
        except OSError:
            return f"I couldn't start the browser for {parts.hostname}, senpai."
        if result.startswith('Opened'):
            if browser:
                _preferred_browser = browser
            print(f'[browser] {selected}: {parts.hostname}')
            return f"Opening {parts.hostname.removeprefix('www.')} in " + (
                "your default browser, senpai." if selected == 'default' else f"{selected.title()}, senpai."
            )
        return result
    if not _URL.match(re.sub(r'\s+dot\s+', '.', target, flags=re.I)):
        return None
    try:
        url, text = _read_page(target)
    except (OSError, http.client.HTTPException, ValueError, LookupError) as exc:
        print(f'[web] {exc}')
        return "I couldn't read that page, senpai. Check the address or try another public page."
    if action.startswith(('scrape', 'extract')):
        print(f'\nExtracted text from {url}\n{text[:12000]}')
        return 'I extracted the page text, senpai. It is in the terminal.'
    print(f'\nSource: {url}')
    return summarize(text[:9000])
