"""C01 adapter-local duplicate/conflict gate over the established Bug.hr board parser."""
from acquisition import bug_hr
from parsel import Selector

def route():
    return bug_hr.routes()[0]

def extract(body,r,stamp,proof):
    class Response:
        url=r["entry"]
        selector=Selector(text=body)
        def css(self,*a):return self.selector.css(*a)
    p=bug_hr.extract(Response(),r,stamp,proof)
    by={};conflicts=set()
    for row in p["observations"]:
        key=row["listing_id"]
        if key in by:
            if row["material"]!=by[key]["material"]:conflicts.add(key)
        else:by[key]=row
    p["observations"]=[v for k,v in by.items() if k not in conflicts]
    s=p["extraction"]
    s.update(parsed=len(p["observations"]),priced=0,conflicts=len(conflicts),ordering_qualified=False)
    # Activity-based order is explicitly unqualified; no complete watermark.
    p["status"]="partial"
    return p,s
