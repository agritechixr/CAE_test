"""The official websites read every morning: exams, central bodies, state commissions, universities, ICAR institutes.

Two kinds of filter decide which links of a page are kept:
- `farm_posts`: posts and exams for agriculture students, on websites that recruit for every department
- `jobs`: vacancies, interviews and project posts (Young Professional, SRF, Project Associate), on farm websites

Checked on 30 December 2026 with a named reader that follows each website's robots.txt. BY_HAND lists the websites
left out: their notices are built by scripts, are not links, their certificate is broken, or the website refuses readers.
"""
import re
from dataclasses import dataclass
from typing import Callable

Keep = Callable[[str, str], bool]

NATIONAL, STATE, ICAR, UNIVERSITY = "Exams and central bodies", "State commissions", "ICAR institutes", "Agricultural universities"

AGRI = re.compile(
    r"agricultur|\bagri\b|agronom|कृषि|krishi|horticultur|उद्यान|\bsoil|मृदा|irrigation|सिंचाई|warehous|भंडार|\bICAR\b|"
    r"assistant engineer|सहायक अभियंता|plant protection|पौधा संरक्षण", re.I)
FARM = re.compile(AGRI.pattern.replace(r"|assistant engineer|सहायक अभियंता", "") + r"|food technolog|farm (machinery|manager)", re.I)
ENGINEER = re.compile(
    r"(assistant|junior|sub).?engineer|सहायक अभियंता|कनिष्ठ अभियंता|अवर अभियंता|उपयंत्री|(engineering|technical) services|"
    r"अभियंत्रण सेवा|अभियांत्रिकी सेवा", re.I)
OTHER_BRANCH = re.compile(r"civil|electric|mechanical|computer|electronic|public health|सिविल|विद्युत|यांत्रिक", re.I)
POST = re.compile(  # names a post or an interview
    r"walk.?in|interview|young professional|\bYP\b|\bYP.?I|\bSRFs?\b|\bJRFs?\b|research (associate|fellow)|"
    r"project (assistant|associate|scientist|staff|fellow)|engagement of|hiring|contractual|\bposts? of\b|positions? of|"
    r"field (assistant|investigator)|technical assistant|साक्षात्कार|रिक्त पद|यंग प्रोफेशनल|वॉक", re.I)
VACANCY = re.compile(r"recruit|vacanc|appointment|भर्ती|भरती|रिक्ति", re.I)  # also the name of a menu: only in a full sentence
NOT_NEW = re.compile(  # results, lists, forms, news and office matters are not a new vacancy
    r"result|select(ed|ion) (list|candidate)|\bselected\b|shortlist|short.?listed|\blist of\b|merit|\bmarks?\b|\bscore|answer key|"
    r"tender|quotation|auction|annual report|recruitment (rules|cell|board)|archive|"
    r"cancel|postpone|complaint|admit card|rejection|deficiency|induction|orientation|training|inaugurat|organi[sz]es|"
    r"honorary|withdraw|centrali[sz]ed|\binner|deputation|inter.?institutional|chowkidar|helper|climber|"
    r"परिणाम|निविदा|सूची|भर्ती बोर्ड|भर्ती नियम", re.I)
FORM = re.compile(r"proforma|application form|bio.?data|\bformat\b|आवेदन पत्र|आवेदन प्रपत्र|प्रारूप", re.I)
ADVERT = re.compile(r"advert|notif|walk.?in|interview|engagement|recruit", re.I)  # ... with these it is more than a form


def farm_posts(title: str, url: str) -> bool:
    if len(title) < 15 or re.search(r"tender|quotation|निविदा|rejection|deficiency|short.?list|शोर्ट|marks? list", title, re.I):
        return False
    return bool(FARM.search(title)) or bool(ENGINEER.search(title) and not OTHER_BRANCH.search(title))


def jobs(title: str, url: str) -> bool:
    if len(title) < 20 or NOT_NEW.search(title) or (FORM.search(title) and not ADVERT.search(title)):
        return False
    return bool(POST.search(title)) or (len(title) >= 45 and bool(VACANCY.search(title)))


@dataclass(frozen=True)
class Source:
    code: str
    name: str
    url: str
    exam_code: str | None
    keep: Keep = lambda title, url: True  # (title, absolute url) -> is this a notice link?
    all_relevant: bool = False
    ticker: bool = False  # notices are the items of a news ticker (text with a link), not plain links
    group: str = NATIONAL
    rows: bool = False  # links say only "Download": the title is the text of their table row or list item
    fresh_only: bool = False  # the page also lists old notices: leave those out
    show_days: int | None = None  # approved notices leave the home page after this many days (project posts close soon)


def _farm(code: str, name: str, url: str, group: str = STATE, exam: str | None = None) -> Source:
    return Source(code, name, url, exam, keep=farm_posts, all_relevant=True, group=group, rows=True, fresh_only=True)


def _jobs(code: str, name: str, url: str, group: str = ICAR, relevant: bool = False) -> Source:
    """relevant: the institute works in agricultural engineering, so its posts come first in the admin list."""
    return Source(code, name, url, None, keep=jobs, all_relevant=relevant, group=group, rows=True, fresh_only=True, show_days=30)


SOURCES = [
    Source("bpsc", "BPSC (bpsc.bihar.gov.in)", "https://bpsc.bihar.gov.in/", "BPSC_AE",
           keep=lambda t, u: "/wp-content/uploads/" in u and len(t) >= 25),
    # The GATE site moves to the organising IIT every year: update this address when GATE 2028's site opens.
    # Its announcements are the news ticker at the top of the home page.
    Source("gate", "GATE 2027 (gate2027.iitm.ac.in)", "https://gate2027.iitm.ac.in/", "GATE_AG",
           keep=lambda t, u: len(t) >= 20, all_relevant=True, ticker=True),
    _farm("nta", "NTA (nta.ac.in)", "https://nta.ac.in/", NATIONAL),
    _farm("ibps", "IBPS (ibps.in)", "https://www.ibps.in/", NATIONAL),
    _jobs("icar-hq", "ICAR vacancies (icar.org.in)", "https://icar.org.in/en/vacancies", NATIONAL, True),
    _farm("asrb", "ASRB (asrb.gov.in)", "https://asrb.gov.in/", NATIONAL),
    _jobs("dare", "DARE (dare.gov.in)", "https://dare.gov.in/", NATIONAL, True),
    _jobs("manage", "MANAGE vacancies (manage.gov.in)", "https://www.manage.gov.in/vacancies/vacancies.asp", NATIONAL),
    _jobs("naarm", "NAARM careers (naarm.org.in)", "https://naarm.org.in/announcements/careers/", NATIONAL),
    _jobs("niam", "NIAM, agricultural marketing (niam.res.in)", "https://niam.res.in/Recruitment", NATIONAL),

    _farm("uppsc", "Uttar Pradesh: UPPSC", "https://uppsc.up.nic.in/CandidatePages/Notifications.aspx", exam="UPPSC_AE"),
    _farm("btsc", "Bihar: BTSC", "https://btsc.bihar.gov.in/recruitment"),
    _jobs("bihar-agri", "Bihar: Agriculture Department", "https://state.bihar.gov.in/krishi/CitizenHome.html", STATE),
    _farm("mppsc", "Madhya Pradesh: MPPSC", "https://mppsc.mp.gov.in/"),
    _farm("mpesb", "Madhya Pradesh: MPESB", "https://esb.mp.gov.in/e_default.html", exam="MPESB_G3_AE"),
    _farm("jpsc", "Jharkhand: JPSC", "https://jpsc.gov.in/"),
    _farm("jssc", "Jharkhand: JSSC", "https://jssc.jharkhand.gov.in/"),
    _farm("cgpsc", "Chhattisgarh: CGPSC", "https://psc.cg.gov.in/Advertisement.php"),
    _farm("opsc", "Odisha: OPSC", "https://opsc.gov.in/advertisement/"),
    _farm("ossc", "Odisha: OSSC", "https://ossc.gov.in/"),
    _farm("osssc", "Odisha: OSSSC", "https://osssc.gov.in/Public/Pages/Advertisements.aspx"),
    _farm("wbpsc", "West Bengal: WBPSC", "https://psc.wb.gov.in/advertisement.jsp"),
    _farm("hssc", "Haryana: HSSC", "https://hssc.gov.in/advertisement"),
    _farm("psssb", "Punjab: PSSSB", "https://sssb.punjab.gov.in/previous-advertisements/"),
    _farm("jkpsc", "Jammu and Kashmir: JKPSC", "https://jkpsc.nic.in/"),
    _farm("ukpsc", "Uttarakhand: UKPSC", "https://psc.uk.gov.in/"),
    _farm("uksssc", "Uttarakhand: UKSSSC", "https://sssc.uk.gov.in/recruitment-notification/"),
    _farm("gpsc", "Gujarat: GPSC", "https://gpsc.gujarat.gov.in/dashboard?stage=Advertisement"),
    _farm("goapsc", "Goa: GPSC", "https://gpsc.goa.gov.in/"),
    _jobs("mh-agri", "Maharashtra: Agriculture Department", "https://krishi.maharashtra.gov.in/", STATE),
    _farm("tnpsc", "Tamil Nadu: TNPSC", "https://tnpsc.gov.in/English/Notification.aspx"),
    _farm("kerala", "Kerala: Kerala PSC", "https://www.keralapsc.gov.in/notifications"),
    _farm("tgpsc", "Telangana: TGPSC", "https://websitenew.tgpsc.gov.in/directRecruitment"),
    _farm("apsc", "Assam: APSC", "https://apsc.nic.in/latest_page.php"),

    _jobs("rpcau", "RPCAU Pusa, Bihar", "https://rpcau.ac.in/career/", UNIVERSITY),
    _jobs("jnkvv", "JNKVV Jabalpur, Madhya Pradesh", "https://www.jnkvv.org/vacancies-recruitment", UNIVERSITY),
    _jobs("pau", "PAU Ludhiana, Punjab", "https://pau.edu/index.php?_act=manageVacancy&DO=viewVacancy&intSubID=147", UNIVERSITY),
    _jobs("hau", "HAU Hisar, Haryana", "https://www.hau.ac.in/", UNIVERSITY),

    # Engineering, soil, water, post-harvest and dryland institutes first: closest to our students.
    _jobs("ciphet", "CIPHET Ludhiana (post-harvest engineering)", "https://ciphet.res.in/notice-board/recruitments/walk-in-interview/", relevant=True),
    _jobs("iiwm", "IIWM Bhubaneswar (water management)", "https://www.iiwm.res.in/Employment-Opportunity.php", relevant=True),
    _jobs("iiss", "IISS Bhopal (soil science)", "https://iiss.res.in/recruitment.php", relevant=True),
    _jobs("cssri", "CSSRI Karnal (soil salinity)", "https://cssri.res.in/employment/", relevant=True),
    _jobs("crida", "CRIDA Hyderabad (dryland farming)", "https://www.icar-crida.res.in/recruit.html", relevant=True),
    _jobs("cazri", "CAZRI Jodhpur (arid zone)", "https://www.cazri.res.in/English/job-vacancies.php", relevant=True),
    _jobs("nbsslup", "NBSS&LUP Nagpur (soil survey)", "https://icar-nbsslup.org.in/jobs_viewmore/", relevant=True),
    _jobs("circot", "CIRCOT Mumbai (cotton technology)", "https://circot.icar.gov.in/careers", relevant=True),
    _jobs("iifsr", "IIFSR Modipuram (farming systems)", "https://www.iifsr.org.in/Recruitments.php", relevant=True),
    _jobs("iari", "IARI New Delhi", "https://iari.res.in/bms/announcements/jobs.php", relevant=True),
    _jobs("rcer", "RCER Patna (eastern region)", "https://icarrcer.org.in/recruitment-vacancy/", relevant=True),
    _jobs("dwr", "DWR Jabalpur (weed research)", "https://dwr.org.in/Jobs.aspx"),
    _jobs("ccari", "CCARI Goa (coastal region)", "https://ccari.res.in/vacancy.html"),
    _jobs("crri", "CRRI Cuttack (rice)", "https://icar-crri.in/walk-in-intervew/"),
    _jobs("iimr", "IIMR Ludhiana (maize)", "https://www.iimr.res.in/events/vacancy"),
    _jobs("millets", "IIMR Hyderabad (millets)", "https://www.millets.res.in/ad.php"),
    _jobs("isri", "ISRI Lucknow (sugarcane)", "https://isri.res.in/iisr/pages/vacancynotice-hindi.jsp"),
    _jobs("sbi-cane", "Sugarcane Breeding Institute, Coimbatore", "https://sugarcane.res.in/?page_id=3292"),
    _jobs("iiwbr", "IIWBR Karnal (wheat and barley)", "https://iiwbr.org.in/"),
    _jobs("cicr", "CICR Nagpur (cotton)", "https://cicr.org.in/jobs/"),
    _jobs("iipr", "IIPR Kanpur (pulses)", "https://www.icar-iipr.org.in/jobs/"),
    _jobs("iivr", "IIVR Varanasi (vegetables)", "https://icariivr.org.in/notification/recruitment/"),
    _jobs("cpri", "CPRI Shimla (potato)", "https://icarcpri.res.in//content/Index/?qlid=139&Ls_is=10349&lngid=1"),
    _jobs("ctcri", "CTCRI Thiruvananthapuram (tuber crops)", "https://www.ctcri.org/en/careers"),
    _jobs("cpcri", "CPCRI Kasaragod (coconut)", "https://cpcri.gov.in/page/vacancies"),
    _jobs("iiopr", "IIOPR Pedavegi (oil palm)", "https://iiopr.org.in/en/opportunities"),
    _jobs("nirca", "NIRCA Rajahmundry (commercial agriculture)", "https://nirca.icar.gov.in/employment.php"),
    _jobs("dogr", "DOGR Pune (onion and garlic)", "https://www.dogr.res.in/"),
    _jobs("nrcb", "NRCB Tiruchirappalli (banana)", "https://nrcb.org.in/Pages/job_opportunities"),
    _jobs("nrcg", "NRC Grapes, Pune", "https://www.nrcgrapes.in/Employment-opportunities.htm"),
    _jobs("litchi", "NRC Litchi, Muzaffarpur", "https://nrclitchi.org.in/recruitments/"),
    _jobs("pomegranate", "NRC Pomegranate, Solapur", "https://nrcpomegranate.in/recruitment/"),
    _jobs("ncipm", "NRIIPM New Delhi (pest management)", "https://nriipm.res.in/employmenth.aspx"),
    _jobs("niap", "NIAP New Delhi (agricultural economics)", "https://niap.res.in/Niap_Vacancy.php"),
    _jobs("ciwa", "CIWA Bhubaneswar (women in agriculture)", "https://icar-ciwa.org.in/index.php/opportunities"),
    _jobs("atari-jodhpur", "ATARI Jodhpur (KVKs)", "https://atarijodhpur.res.in/recruitment"),
]

JOB_CODES = {s.code for s in SOURCES if s.show_days}  # project posts: listed after exam notices, no phone alerts

BY_HAND = [  # (name, address): shown on the admin page, to look at now and then
    ("UPSC (refuses automatic readers)", "https://www.upsc.gov.in/"),
    ("UPSSSC, Uttar Pradesh", "https://upsssc.gov.in/AllNotifications.aspx"),
    ("RPSC, Rajasthan", "https://rpsc.rajasthan.gov.in/viewcommon?Slice=RA"),
    ("RSSB, Rajasthan", "https://rssb.rajasthan.gov.in/"),
    ("BSSC, Bihar", "https://bssc.bihar.gov.in/"),
    ("HPSC, Haryana", "https://hpsc.gov.in/"),
    ("MPSC, Maharashtra", "https://mpsc.gov.in/"),
    ("KPSC, Karnataka", "https://kpsc.kar.nic.in/"),
    ("APPSC, Andhra Pradesh", "https://psc.ap.gov.in/"),
    ("HPPSC, Himachal Pradesh", "https://hppsc.hp.gov.in/"),
    ("SSC", "https://ssc.gov.in/"),
    ("CWC", "https://cewacor.nic.in/"),
    ("FCI", "https://fci.gov.in/"),
    ("CIAE Bhopal", "https://ciae.res.in/"),
    ("NISA Ranchi", "https://www.nisa.res.in/index.php/vacancies/"),
    ("BAU Sabour", "https://bausabour.ac.in/jobs.aspx"),
]
