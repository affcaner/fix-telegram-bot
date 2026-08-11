import socket
import dns.resolver
import requests
import re
from config import VIRUSTOTAL_API_KEY
from database import add_log, update_domain_status

BTK_BLOCK_REDIRECT_KEYWORDS = [
    "internet2.btk.gov.tr",
    "btk.gov.tr",
    "bilgi teknolojileri ve iletişim kurumu",
    "mahkeme kararı",
    "idari tedbir",
    "erişimin engellenmesi"
]

SAFENET_BLOCK_KEYWORDS = [
    "güvenli internet",
    "güvenli net",
    "aile profili",
    "çocuk profili",
    "güvenli internet profili engeli"
]

def check_tib_status(domain):
    """
    Real TİB / BTK Court Order Block Checker.
    Checks DNS resolution and HTTP redirect headers for BTK block landing pages.
    """
    clean_domain = domain.replace("https://", "").replace("http://", "").split("/")[0].strip()
    
    # Test 1: DNS Resolution Check via Turkish ISP DNS
    try:
        resolver = dns.resolver.Resolver()
        resolver.nameservers = ['195.175.39.49', '8.8.8.8']
        answers = resolver.resolve(clean_domain, 'A')
        resolved_ips = [rdata.address for rdata in answers]
        
        # BTK redirect IPs (e.g. 195.175.x.x BTK landing server)
        for ip in resolved_ips:
            if ip.startswith("195.175.") or ip.startswith("212.156."):
                add_log("warning", f"TİB Tespiti (DNS IP): {clean_domain} -> {ip}")
                return True
    except Exception as dns_err:
        pass

    # Test 2: HTTP Redirect & HTML Title Check
    try:
        url = f"http://{clean_domain}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        res = requests.get(url, headers=headers, timeout=8, allow_redirects=True)
        final_url = res.url.lower()
        content = res.text.lower()

        for kw in BTK_BLOCK_REDIRECT_KEYWORDS:
            if kw in final_url or kw in content:
                add_log("warning", f"TİB Tespiti (HTTP Redirect/Title): {clean_domain} -> {final_url}")
                return True

    except requests.exceptions.RequestException as req_err:
        # If connection refused or socket timeout specifically on Turkish ISP block
        pass

    return False


def check_safenet_status(domain):
    """
    Real Güvenli İnternet (SafeNet Family / Child Profile Filter) Checker.
    """
    clean_domain = domain.replace("https://", "").replace("http://", "").split("/")[0].strip()

    try:
        url = f"http://{clean_domain}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SafeNetFilterCheck/1.0"
        }
        res = requests.get(url, headers=headers, timeout=6, allow_redirects=True)
        final_url = res.url.lower()
        content = res.text.lower()

        for kw in SAFENET_BLOCK_KEYWORDS:
            if kw in final_url or kw in content:
                add_log("warning", f"Güvenli Net Engeli Tespiti: {clean_domain}")
                return False  # Not clean (SafeNet blocked)

    except Exception:
        pass

    return True  # Clean


def check_virustotal_status(domain, api_key=None):
    """
    Real VirusTotal API v3 Domain Threat Score Checker.
    """
    clean_domain = domain.replace("https://", "").replace("http://", "").split("/")[0].strip()
    active_key = api_key or VIRUSTOTAL_API_KEY

    if not active_key:
        # Fallback clean if API key not set
        return {"is_clean": True, "malicious_count": 0, "notice": "VirusTotal API Key tanımlanmamış (Varsayılan Temiz)"}

    try:
        vt_url = f"https://www.virustotal.com/api/v3/domains/{clean_domain}"
        headers = {
            "x-apikey": active_key,
            "accept": "application/json"
        }
        res = requests.get(vt_url, headers=headers, timeout=10)
        
        if res.status_code == 200:
            data = res.json()
            stats = data.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
            malicious = stats.get("malicious", 0)
            phishing = stats.get("suspicious", 0)
            total_flagged = malicious + phishing

            is_clean = total_flagged == 0
            add_log("info", f"VirusTotal Sorgusu ({clean_domain}): {total_flagged} güvenlik servisi zararlı/phishing bildirdi.")
            
            return {
                "is_clean": is_clean,
                "malicious_count": total_flagged,
                "stats": stats
            }
        elif res.status_code == 404:
            return {"is_clean": True, "malicious_count": 0, "notice": "VirusTotal veritabanında henüz kayıt yok (Temiz)"}
        else:
            return {"is_clean": True, "malicious_count": 0, "notice": f"VirusTotal API Yanıtı: {res.status_code}"}

    except Exception as e:
        add_log("error", f"VirusTotal API Sorgu Hatası ({clean_domain}): {str(e)}")
        return {"is_clean": True, "malicious_count": 0, "notice": f"API Hatası: {str(e)}"}


def check_full_domain(domain):
    """
    Runs complete TİB + Güvenli Net + VirusTotal real-time checks on domain.
    """
    is_tib = check_tib_status(domain)
    is_safenet_clean = check_safenet_status(domain)
    vt_result = check_virustotal_status(domain)

    # Save check result to database
    update_domain_status(
        full_domain=domain,
        is_tib=is_tib,
        is_safenet_clean=is_safenet_clean,
        is_virustotal_clean=vt_result["is_clean"],
        vt_count=vt_result["malicious_count"]
    )

    return {
        "domain": domain,
        "is_tib": is_tib,
        "is_safenet_clean": is_safenet_clean,
        "is_virustotal_clean": vt_result["is_clean"],
        "virustotal_count": vt_result["malicious_count"],
        "is_fully_clean": (not is_tib) and is_safenet_clean and vt_result["is_clean"]
    }
