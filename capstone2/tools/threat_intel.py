import os
import requests
CISA_KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
NVD_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"

def search_cisa_kev(query: str, limit: int = 8) -> list[dict]:
    try:
        r = requests.get(CISA_KEV_URL, timeout=25); r.raise_for_status()
        items = r.json().get("vulnerabilities", [])
        terms = [x.lower() for x in query.split() if len(x) > 2]
        scored = []
        for item in items:
            hay = " ".join(str(item.get(k, "")) for k in ("cveID", "vendorProject", "product", "vulnerabilityName", "shortDescription")).lower()
            score = sum(t in hay for t in terms)
            if score: scored.append((score, item))
        scored.sort(key=lambda x: (x[0], x[1].get("dateAdded", "")), reverse=True)
        return [dict(x[1]) for x in scored[:limit]]
    except Exception as e:
        return [{"source": "CISA KEV", "error": str(e)}]

def search_nvd(cve_id: str = "", keyword: str = "", limit: int = 10) -> list[dict]:
    params = {"resultsPerPage": min(max(limit, 1), 20)}
    if cve_id.strip().upper().startswith("CVE-"):
        params["cveId"] = cve_id.strip().upper()
    elif keyword.strip():
        params["keywordSearch"] = keyword.strip()
    else:
        return []
    headers = {}
    if os.getenv("NVD_API_KEY"):
        headers["apiKey"] = os.environ["NVD_API_KEY"]
    try:
        r = requests.get(NVD_URL, params=params, headers=headers, timeout=25); r.raise_for_status()
        return r.json().get("vulnerabilities", [])
    except Exception as e:
        return [{"source": "NVD", "error": str(e)}]
