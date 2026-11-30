from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from engine.field_extract import extract_fields


def test_explicit_meta_and_jsonld_fields_with_evidence():
    html='''<meta property="og:title" content="Example title"><script type="application/ld+json">{"author":{"name":"Ari"},"offers":{"price":"12.50"}}</script>'''
    got=extract_fields(html, {'title':'og:title','author':'jsonld.author.name','price':'jsonld.offers.price','missing':'og:missing'})
    assert got['fields']=={'title':'Example title','author':'Ari','price':'12.50'}
    assert got['missing']==['missing']
    assert all(got['evidence'][k] for k in ('title','author','price'))

def test_invalid_jsonld_is_missing_not_crash():
    got=extract_fields('<script type="application/ld+json">{nope</script>', {'x':'jsonld.x'})
    assert got['fields']=={} and got['missing']==['x']


def test_meta_prefix_and_apostrophe_values():
    html = """<meta name="description" content="Plain desc"><meta property="og:title" content="Don't stop">
<meta content='Reversed' name='author'>"""
    got = extract_fields(html, {'d': 'meta:description', 't': 'og:title', 'a': 'meta:author'})
    assert got['fields'] == {'d': 'Plain desc', 't': "Don't stop", 'a': 'Reversed'}
    assert got['missing'] == []


def test_fetch_projects_fields_from_raw_html_on_default_path(monkeypatch):
    """Default extraction turns HTML into markdown and drops <meta>/JSON-LD, so a
    field projection must fetch with extraction off and read the raw body."""
    from engine import fetch_chain
    html = ('<html><head><meta property="og:title" content="Example Title">'
            '<meta name="description" content="Plain description">'
            '<script type="application/ld+json">{"author":{"name":"Ari"}}</script>'
            '</head><body><p>' + 'Body text. ' * 30 + '</p></body></html>')
    md = fetch_chain._extract_response(fetch_chain._PWResp(html, 'http://x/'), 'http://x/')[1]
    assert 'og:title' not in md  # the markup the selectors need is gone after extraction
    seen = {}

    def fake_fetch(url, **kwargs):
        seen.update(kwargs)
        content = html if kwargs.get('enable_extraction') is False else md
        return fetch_chain.FetchResult(ok=True, content=content, final_url=url)

    monkeypatch.setattr(fetch_chain, '_fetch', fake_fetch)
    r = fetch_chain.fetch('http://x/', fields={'title': 'og:title', 'desc': 'meta:description',
                                               'author': 'jsonld.author.name'})
    assert seen.get('enable_extraction') is False
    assert r.fields == {'title': 'Example Title', 'desc': 'Plain description', 'author': 'Ari'}
    assert r.field_errors == []
    seen.clear()
    fetch_chain.fetch('http://x/')
    assert 'enable_extraction' not in seen  # no projection → default extraction untouched
