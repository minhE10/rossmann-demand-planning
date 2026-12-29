"""Read-only smoke test for the two Rossmann V4 web services."""
import argparse
import json
import math
from urllib.request import urlopen
from urllib.parse import urlencode


def check(api, dashboard):
    def read(base, path, as_json=True):
        with urlopen(base.rstrip('/')+path, timeout=120) as response:
            payload = response.read().decode('utf-8')
        return json.loads(payload) if as_json else payload

    def require(ok, message):
        if not ok:
            raise RuntimeError(message)

    require(read(dashboard, '/_stcore/health', False).strip()=='ok','Dashboard unhealthy')
    require('streamlit' in read(dashboard,'/',False).lower(),'Expected Streamlit root page')
    options = read(api,'/options')
    require(options['model']=='CatBoost' and len(options['stores'])==30 and
            len(options['origins'])==5,'Unexpected forecast configuration')
    query = urlencode(dict(store=69,origin='2015-06-19'))
    result = read(api,'/forecast?'+query)
    require(result['replay'] and len(result['daily'])==14 and
            math.isclose(result['order'],2035.8606292441207,abs_tol=.01),'Replay mismatch')
    require(all(0<=r['lower']<=r['sales']<=r['upper'] for r in result['daily']),
            'Invalid forecast interval')
    sales = {r['date']:r['sales'] for r in result['daily']}
    shap = read(api,'/explain?'+query)
    require(shap and all(math.isclose(sum(v for k,v in r.items() if k!='date'),
                                      sales[r['date']],abs_tol=.01) for r in shap),'SHAP mismatch')
    choices = read(api,'/scenarios?category=fresh&probability=0.15&fee=25')
    require(len(choices)==24 and [(r['review'],r['q'],r['extra']) for r in choices if r['selected']]
            ==[(4,90,2)],'Policy mismatch')
    plans=[read(api,'/planning?'+query+'&category='+c) for c in ['fresh','shelf']]
    require(all(len(p['daily'])==14 for p in plans) and
            all(math.isclose(sum(p['daily'][i]['forecast'] for p in plans),d['sales'],abs_tol=.01)
                for i,d in enumerate(result['daily'])),'Category reconciliation mismatch')
    return dict(api=api,dashboard=dashboard,model=options['model'],days=len(sales),categories=len(plans),
                policies=len(choices),order=result['order'],status='ok')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--api',default='http://127.0.0.1:8002')
    parser.add_argument('--dashboard',default='http://127.0.0.1:8503')
    args=parser.parse_args()
    print(json.dumps(check(args.api,args.dashboard),indent=2))
