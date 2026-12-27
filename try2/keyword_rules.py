"""Simple keyword rules for the second try. Plain Python, no AI.

This started as a copy of step0/keyword_rules.py, which stays frozen. The fixes
here are general ones, found by using the first 40 test replies as practice.

answer(checks, question, reply, reply_date) returns "matches", "contradicts" or
"can't check". The date is used for replies such as "I moved in in January".

How it works:
1. Work out what the bank's question is about (address, phone, job, ...).
2. Look for claims in the reply about each kind of check result.
3. Any claim that clashes with a check result          -> contradicts
   A claim that fits AND is about the question's topic -> matches
   Anything else                                       -> can't check
"""

import re
from datetime import date

MATCHES = "matches"
CONTRADICTS = "contradicts"
CANT_CHECK = "can't check"

FOREVER = float("inf")

NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15,
    "eighteen": 18, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
}
NUMBER = r"(?:\d+(?:\.\d+)?|" + "|".join(NUMBERS) + r"|(?:a )?couple(?: of)?)"
MONTHS_IN = {"day": 1 / 30, "week": 1 / 4.3, "month": 1, "year": 12}
DURATION = re.compile(
    rf"\b(half an?|{NUMBER}|an?|few)\s+(day|week|month|year)s?\b( and a half)?"
)
PEOPLE = (
    r"(?:brother|sister|friend|housemate|flatmate|roommate|partner|wife|husband|"
    r"mum|mom|mother|dad|father|parent|son|daughter|cousin|uncle|aunt|colleague|"
    r"neighbour|neighbor|family|kid|child|children|relative)s?"
)
DEVICE = r"\b(?:device|phone|computer|laptop|tablet|pc|ipad)\b"
APPLY = r"\b(?:appl(?:y|ied|ying|ications?)|sign(?:ed)? up|open(?:ed)? (?:an )?accounts?)\b"


MONTH_NAMES = ("january february march april may june july august september "
               "october november december").split()
SEASONS = {"spring": (3, 5), "summer": (6, 8), "autumn": (9, 11), "fall": (9, 11), "winter": (12, 2)}
SPECIAL_DAYS = {"new year": 1, "valentine": 2, "easter": 4, "halloween": 10, "christmas": 12}


# ---------- small helpers ----------

def normalise(text):
    """Lower case, plain apostrophes, and short forms written out."""
    text = text.lower().replace("\u2019", "'")
    # People often leave the apostrophe out.
    text = re.sub(r"\b(do|does|did|is|was|are|were|have|has|had|would|could|should|ca|wo)nt\b", r"\1n't", text)
    text = re.sub(r"\bim\b", "i'm", re.sub(r"\bive\b", "i've", text))
    for short, full in (
        ("can't", "can not"), ("cannot", "can not"), ("won't", "will not"),
        ("n't", " not"), ("i'm", "i am"), ("i've", "i have"), ("we've", "we have"),
        ("it's", "it is"), ("that's", "that is"), ("no problem", ""),
    ):
        text = text.replace(short, full)
    return re.sub(r"\s+", " ", text).strip()


def mark_dates(text, today):
    """Swap calendar dates for a marker with a range of months ago, such as <4:7>."""
    this_month = today.month + (today.day - 1) / 30

    def ago(month):
        """Months since the middle of the most recent such month."""
        return (this_month - (month + 0.5)) % 12 if month != today.month else 0

    def month_marker(found):
        month = MONTH_NAMES.index(found.group(1)) + 1
        middle = ago(month)
        year = found.group(2)
        if year and year.isdigit():
            middle = (today.year - int(year)) * 12 + this_month - (month + 0.5)
        elif year and month < today.month:
            middle += 12  # "in March last year"
        return f" <{max(0, middle - 1.5):.1f}:{middle + 1.5:.1f}> "

    def season_marker(found):
        first, last = SEASONS[found.group(2)]
        low, high = ago(last), ago(first)
        if high < low:  # We are in the middle of this season now.
            low = 0
        extra = 12 if found.group(1) == "last" else 0
        return f" <{max(0, low - 1.5):.1f}:{high + 1.5 + extra:.1f}> "

    def day_marker(found):
        middle = ago(SPECIAL_DAYS[found.group(1)])
        return f" <{max(0, middle - 1.5):.1f}:{middle + 1.5:.1f}> "

    def year_marker(found):
        newest = (today.year - int(found.group(1))) * 12 + this_month - 13
        return f" <{max(0, newest):.1f}:{newest + 12:.1f}> "

    lead = r"\b(?:in|since|early|late|last|this|around|by|of|from|during|after|before) (?:early |late |mid[- ])?"
    text = re.sub(lead + "(" + "|".join(MONTH_NAMES) + r")\b,?(?: (?:of )?((?:19|20)\d\d|last year))?", month_marker, text)
    text = re.sub(r"\b(last|this|in|since|during|in the|over the|the) (" + "|".join(SEASONS) + r")\b", season_marker, text)
    text = re.sub(r"\b(" + "|".join(SPECIAL_DAYS) + r")(?:'s)?(?: day| eve)?\b", day_marker, text)
    return re.sub(r"\b(?:in|since|from|during) ((?:19|20)\d\d)\b", year_marker, text)


def has(pattern, text):
    return re.search(pattern, text) is not None


def is_negated(text, start, reach=30):
    """Is there a "not", "no" or "never" just before this place?"""
    return has(r"\b(?:not|no|never|without|hardly|nor)\b", text[max(0, start - reach):start])


def says(pattern, clause):
    """True if the clause says it, False if it says the opposite, else None."""
    found = re.search(pattern, clause)
    if not found:
        return None
    return not is_negated(clause, found.start())


def split_reply(reply):
    """Return ("yes" / "no" / None, list of clauses)."""
    opening = None
    found = re.match(r"(yes|yeah|yep|yup|no|nope|nah)\b[\s,.!:;-]*", reply)
    if found and not has(r"^no (?:one|other)\b", reply):
        opening = "yes" if found.group(1).startswith("y") else "no"
        reply = reply[found.end():]
    clauses = re.split(r"[.!?;](?:\s|$)|\bbut\b|\bbefore that\b", reply)
    return opening, [c.strip() for c in clauses if c.strip()]


def number_value(word):
    if "couple" in word:
        return 2
    return NUMBERS[word] if word in NUMBERS else float(word)


# ---------- what is the question about? ----------

def question_topics(q):
    if has(r"\b(?:sent|send|submit(?:ted)?|filled)\b.*\bapplication\b|\bappl(?:y|ied) from (?:where|abroad)\b", q):
        return {"location"}
    if has(DEVICE, q) and has(APPLY + r"|\b(?:used?|share)\b", q) and not has(r"phone number", q):
        return {"device"}
    if has(r"\b(?:anyone|anybody|someone|people|others)\b", q) and has(APPLY, q):
        return {"device"}
    if has(r"\be-?mail\b", q):
        return {"email"}
    if has(r"\bphone\b|\bcall you\b|\bnumber\b", q):
        return {"phone"}
    if has(r"\b(?:work|working|job|employ\w*|income|earn\w*|pay (?:it |this )?back|repay\w*)\b", q):
        return {"job"}
    if has(r"\b(?:address|liv(?:e|ed|ing)|mov(?:e|ed)|home)\b", q):
        return {"address"}
    return set()


# ---------- address record ----------

def month_ranges(clause):
    """Turn "about two years" into a range of months, such as (18, 30)."""
    ranges = []
    for found in DURATION.finditer(clause):
        amount, unit, half = found.groups()
        before = clause[max(0, found.start() - 22):found.start()]
        size = MONTHS_IN[unit]
        if amount == "few":
            low, high = (2 * size, 8 * size)
        else:
            if amount.startswith("half"):
                count = 0.5
            elif amount in ("a", "an"):
                count = 1
            else:
                count = number_value(amount)
            months = (count + (0.5 if half else 0)) * size
            slack = max(1, months * 0.25)
            low, high = months - slack, months + slack
            if has(r"\b(?:over|more than|at least|longer than)\b", before):
                low, high = months * 0.95, FOREVER
            elif has(r"\b(?:under|less than|not even|within|in the (?:last|past))\b", before):
                low, high = 0, months
        ranges.append((low, high))
    seasons = re.search(rf"\b({NUMBER}) (?:christmases|new years|summers|winters|springs|autumns|birthdays)\b", clause)
    if seasons:  # Two Christmases means at least one whole year.
        ranges.append(((number_value(seasons.group(1)) - 1) * 12, FOREVER))
    if not ranges:  # No "three years" style time, so look for calendar dates.
        ranges = [(float(a), float(b)) for a, b in re.findall(r"<([\d.]+):([\d.]+)>", clause)]
    if ranges:
        return ranges
    if has(r"\b(?:yesterday|today|this week|last week|last weekend|few days ago)\b", clause):
        return [(0, 1)]
    if has(r"\b(?:this month|last month)\b", clause):
        return [(0, 2)]
    if has(r"\blast year\b", clause):
        return [(1, 24)]
    if has(r"\b(?:for years|many years|decades|all my life|whole life|long time|for ages)\b", clause):
        return [(24, FOREVER)]
    if has(r"\b(?:not|never) (?:\w+ )?(?:moved|changed address)\b", clause):
        return [(6, FOREVER)]
    if has(r"\b(?:just|recently|newly|only just) (?:\w+ )?moved\b|\bnew here\b|\bmoved (?:in |here )?recently\b", clause):
        return [(0, 6)]
    return []


def address_claims(checks, q, asked, opening, clauses):
    actual = float(checks["months_at_address"])
    ranges = []
    if asked and opening:
        limit = month_ranges(q)
        if has(r"\bmoved?\b", q):
            recent = 12 if has(r"last year", q) else (limit[0][1] if limit else 6)
            ranges.append((0, recent) if opening == "yes" else (recent * 0.95, FOREVER))
        elif has(r"\b(?:more than|over|longer than)\b", q) and limit:
            edge = limit[0][0]
            ranges.append((edge, FOREVER) if opening == "yes" else (0, edge * 1.05))
    strong = r"\b(?:lived?|living|moved (?:in|here|house|home)|same (?:address|house|flat|place)|at (?:this|my) (?:address|house|flat|place))\b"
    other = r"\b(?:phone|number|e-?mail|laptop|device|(?:at|my|for) work|work(?:ed|ing)? (?:as|at|for|in)|job|business|abroad|overseas|visiting|old address|previous|used to|moved out)\b"
    for clause in clauses:
        if has(strong, clause) and not has(r"\b(?:abroad|overseas|previous|old address|used to|moved out)\b", clause):
            ranges += month_ranges(clause)
        elif asked and not has(other, clause):
            ranges += month_ranges(clause)
    claims = [low <= actual <= high for low, high in ranges]
    # Signs of a recent move can fit, but on their own they can never clash.
    settling = r"\bunpack\w*\b|\bboxes\b|\bnew neighbou?rs?\b|\b(?:got|picked up|collected) the keys\b|\bsettling in\b"
    if asked and actual <= 12 and any(has(settling, c) for c in clauses):
        claims.append(True)
    return claims


# ---------- phone check ----------

def phone_claims(checks, q, asked, opening, clauses):
    in_service = checks["phone_valid"] == "yes"
    recent = r"\b(?:today|yesterday|this (?:morning|afternoon|evening|week)|last night|every ?day|daily|all the time|regularly|(?:minutes?|hours?) ago)\b"
    works = (
        r"\b(?:it|number|phone|line) (?:still |definitely |always )?(?:works|is working|is active|is in use|is in service|is on)\b"
        r"|\b(?:ringing|calling|phoning|texting) (?:me|up|in)\b|\b(?:try|ring|call|phone|text) (?:me |it )?(?:after|before|between|in the)\b"
        r"|\bleave (?:me )?a (?:message|voicemail)\b"
        r"|\bworks fine\b|\bin service\b|\b(?:call|ring|text|reach|contact) me (?:on|at|any ?time|there)\b"
        r"|\b(?:called|rang|phoned|texted|messaged|reached) me\b"
        r"|\b(?:took|got|had|made|answered|received) (?:a|some|several|my) (?:call|text)s?\b|\balways (?:answer|pick up)\b"
    )
    broken = (
        r"\b(?:disconnected|cut off|out of service|switched off|deactivated|cancelled|canceled|expired|"
        r"mistyped|typo|wrong (?:number|digit)|old number|dead)\b|\bstopped working\b|\bno longer (?:works?|working|in use|active|mine|have)\b"
        r"|\bnot (?:currently )?(?:working|work|active|in use|in service|connected|connect|ring|go through)\b|\bout of order\b"
        r"|\b(?:dead tone|no signal|new sim|new number|recorded (?:message|voice|lady|man|woman)|not (?:been |being )?recogni[sz]ed)\b"
        r"|\b(?:changed|lost) (?:my )?(?:number|phone|sim)\b|\b(?:missed|swapped|mixed up) (?:a |the |two |some )?(?:digit|number)s?\b"
    )
    claims = []
    if asked and opening and has(r"\b(?:reach|call|contact|works?|working|active|in use|in service)\b", q):
        claims.append(opening == "yes")
    for clause in clauses:
        if not asked and not has(r"\b(?:phone number|my number|that number|the number)\b", clause):
            continue
        bad = says(broken, clause)
        if bad:
            claims.append(False)
            continue
        good = says(works, clause)
        if good is not None:
            claims.append(good)
        elif has(r"\buse(?:d)? (?:it|this|that|my|the)\b", clause) and has(recent, clause):
            claims.append(not has(r"\bnot use\b", clause))
        elif asked and has(r"\bwhen\b.*\blast\b", q) and has(recent, clause):
            claims.append(True)
    return [claim == in_service for claim in claims]


# ---------- email check ----------

def email_claims(checks, q, asked, opening, clauses):
    fits_name = checks["email_matches_name"] == "yes"
    claims = []
    if asked and opening and has(r"\bname\b", q):
        claims.append(opening == "yes")
    for clause in clauses:
        if not asked and not has(r"\be-?mail\b", clause):
            continue
        if has(r"\b(?:maiden|married|old|former|previous|business|company|pet)(?:'s)? name\b|\bnickname\b|\bsomeone else's\b"
               rf"|\b(?:belongs to|name of) (?:my |a )?{PEOPLE}\b|\bmy {PEOPLE}'s\b|\brandom\b|\bmade[- ]up\b|\bjoke\b|\bnamed after\b|\b(?:band|team|dog|cat|hobby)\b", clause):
            claims.append(False)
            continue
        found = re.search(r"\bmy (?:(?:own|first|last|full|real|and|sur) ?)*name\b|\bmy initials and\b", clause)
        if found:
            denied = is_negated(clause, found.start(), 60) or has(r"\bname (?:is|does|was) not\b", clause)
            claims.append(not denied)
    return [claim == fits_name for claim in claims]


# ---------- device check ----------

def device_claims(checks, q, asked, opening, clauses):
    others = int(checks["other_apps_same_device_last_2_months"])
    about_device = has(DEVICE, q)
    how_many = asked and has(r"\bhow many\b", q)
    claims, listed = [], []
    if asked and opening and has(r"\b(?:anyone|anybody|someone|others?)\b", q):
        if opening == "yes":
            claims.append(others > 0)
        elif about_device:
            claims.append(others == 0)
    for clause in clauses:
        applying = has(APPLY, clause)
        if not (applying and (has(DEVICE, clause) or asked)) and not (asked and has(APPLY, q)):
            continue
        on_device = about_device or has(DEVICE, clause)
        none = has(
            r"\b(?:nobody|no ?one|none|zero|not anyone|no others?|no more)\b"
            r"|\bnot (?:\w+ ){0,2}(?:any|another)\b", clause)
        if how_many and has(r"\b(?:only|just) (?:this|the|that|my) (?:one|application)\b|\bthe only (?:one|application)\b", clause):
            none = True
        if asked and has(r"\bfirst (?:thing|time|one|form|application|person)\b|\bbrand new\b", clause):
            none = True
        if none:
            if on_device:
                claims.append(others == 0)
            continue
        unit = r"(?! ?(?:day|week|month|year|hour|minute|of us)s?\b)"
        counts = [
            int(number_value(found.group(1))) for found in re.finditer(
                rf"\b({NUMBER})\b{unit}(?: \w+){{0,2}} "
                rf"(?:people|persons|others?|more|applications|accounts|times|{PEOPLE})\b", clause)
            if not is_negated(clause, found.start())
        ]
        if how_many:  # Take every number, so "one from me and two from Dad" adds up.
            counts = [
                int(number_value(found.group(1)))
                for found in re.finditer(rf"\b({NUMBER})\b{unit}", clause)
                if found.group(1) != "one" or has(r"\b(?:sent|did|just|only|maybe|about|made) one\b", clause)
            ]
        relations = [
            number_value(found.group(1)) if found.group(1) else 1
            for found in re.finditer(rf"\b(?:({NUMBER}) (?:\w+ )?|(?:my|our|the|a|her|his) (?:\w+ )?){PEOPLE}\b", clause)
        ]
        if how_many and len(relations) > 1:  # "My wife and our two sons" is three.
            listed.append(others in (sum(relations), sum(counts)))
            continue
        if counts:
            claims.append(others in counts or others == sum(counts))
            continue
        if how_many and says(r"\b(?:a few|several|some|many|lots|loads|plenty|a handful|a bunch)\b", clause):
            claims.append(others > 1)
            continue
        someone = says(rf"\b{PEOPLE}\b", clause)
        if someone and applying:
            claims.append(others > 0)
        elif someone is False and applying and on_device:
            claims.append(others == 0)
    if not claims:  # A total such as "three others" beats adding up a list of people.
        claims = listed
    # Sharing a device can fit other applications, but it can never clash.
    if asked and others > 0 and has(r"\bshare\b", q):
        if any(says(r"\b(?:shared?|sharing)\b", c) or has(rf"\b{PEOPLE} (?:also |sometimes )?uses? it\b", c) for c in clauses):
            claims.append(True)
    return claims


# ---------- country the application was sent from ----------

def location_claims(checks, q, asked, opening, clauses):
    foreign = checks["from_another_country"] == "yes"
    abroad = r"\b(?:abroad|overseas|(?:another|different|foreign) country|out of the country|outside the country)\b"
    travel = r"\b(?:travell?ing|on (?:a |my )?(?:trip|holiday|vacation|business trip|honeymoon)|airport|hotel|away from home|flight|flew|flown|passport|roaming|foreign money|time (?:zone|difference)|jet ?lag)\b"
    home = (
        r"\b(?:at|from) home\b|\bin (?:this|the) country\b|\bfrom my (?:own |current )?(?:address|flat|house|apartment|place|room)\b"
        r"|\b(?:at|in|on) my (?:own )?(?:desk|kitchen|living room|bedroom|room|flat|house|apartment|place|sofa|settee|couch|bed|garden|kitchen table|armchair|chair|front room|study)\b"
        r"|\b(?:room|flat|house|apartment|place) i (?:am )?(?:now |currently )?(?:rent|renting|live in|living in)\b"
    )
    claims = []
    if asked and opening and not has(r"\bor\b", q):
        if has(abroad + "|" + travel, q):
            claims.append((opening == "yes") == foreign)
        elif has(home + r"|\bcurrent address\b", q):
            claims.append((opening == "no") == foreign)
    for clause in clauses:
        if not asked and not has(r"\b(?:sent|filled|submitted)\b|" + APPLY, clause):
            continue
        if has(r"\b(?:i am|we are)\b.*\b(?:home|back)\b.*\bnow\b|\bhome now\b", clause):
            continue  # Where they are now is not where they were then.
        far = says(abroad, clause)
        if far is None and has(r"\bnot (?:left|leave) the country\b", clause):
            far = False
        if far is not None:
            claims.append(far == foreign)
            continue
        near = says(home, clause)
        if near:
            claims.append(not foreign)
        elif foreign and (near is False or says(travel, clause)):
            claims.append(True)  # A trip fits, but on its own it can never clash.
    return claims


# ---------- job check ----------

def job_claims(checks, q, asked, opening, clauses):
    status = checks["job_status"]
    not_now = (
        r"\b(?:when|once|if|until) i (?:get|find|start|have)\b|\bhope to\b|\bstart(?:s|ing)? (?:a |my )?(?:new )?(?:job|work)\b"
        r"|\bused to\b|\b(?:previous|former|old|last) job\b"
    )
    no_job = (
        r"\b(?:unemployed|out of work|between (?:jobs|roles)|job ?seeker|job cent(?:re|er)|laid off|made redundant|jobless)\b|\b(?:lost|left|quit) my job\b"
        r"|\blooking for (?:a |new )*(?:job|work)\b|\b(?:no|not have a|not got a) (?:\w+ )?job\b|\bi am not (?:currently )?(?:working|employed)\b"
    )
    own = (
        r"\bself[- ]employed\b|\bfreelanc\w+\b|\b(?:run|have|own|started|got|built) (?:my|a) (?:own )?(?:\w+ )?business\b"
        r"|\bmy (?:\w+ )?business (?:is|does|has|makes|brings|pays)\b|\bmy (?:clients|customers)\b"
    )
    retired = r"\bi (?:am|have) (?:\w+ )?retired\b|\bmy (?:\w+ )?pension\b"
    student = r"\bi (?:am|study|attend)\b.*\b(?:student|studying|study|university|college)\b|\bmy (?:studies|course|degree|lectures?|exams?|thesis|campus|university|college)\b"
    working = (
        r"\bi (?:do |also |still |currently )?work\b|\bi am (?:\w+ )?(?:employed|working (?:as|at|for|in|full|part))\b"
        r"|\bmy (?:\w+ ){0,2}(?:salary|wages?|paychecks?|payslips?|boss|employer|job|shifts?)\b"
        r"|\b(?:have|got) an? (?:[\w-]+ ){0,2}job\b"
        r"|\bin (?:full|part)[- ]time (?:employment|work)\b|\b(?:with|for) the same (?:company|firm|employer)\b|\bpayday\b"
    )
    finished = r"\b(?:finished|completed|left) (?:my )?(?:studying|studies|university|college|uni|degree|course)\b|\bi graduated\b"
    # Looking for work can fit having no job, but on its own it can never clash.
    hunting = (
        r"\bmy (?:cv|resume)\b|\b(?:job )?interviews?\b|\bjob ?hunt\w*\b|\bapplying for (?:jobs|work)\b|\blet go\b|\bbenefits\b"
        r"|\b(?:factory|shop|firm|company|office|plant) (?:has |was )?(?:shut|closed|went under)\b"
    )
    claims = []
    if asked and opening and has(r"\b(?:are|do) you (?:\w+ )?(?:work|working|employed|have a job)\b", q):
        if status != "student":
            claims.append((opening == "yes") == (status in ("employed", "self-employed")))
    for clause in clauses:
        if status == "student" and has(finished, clause):
            claims.append(False)
            continue
        if status == "unemployed" and has(hunting, clause):
            claims.append(True)
            continue
        if has(not_now, clause):
            continue
        if has(no_job, clause):
            if status == "unemployed":
                claims.append(True)
            elif status in ("employed", "self-employed"):
                claims.append(False)
        elif says(own, clause):
            if status == "self-employed":
                claims.append(True)
            elif status in ("unemployed", "retired"):
                claims.append(False)
        elif says(retired, clause):
            claims.append(status == "retired")
        elif says(student, clause):
            if status == "student":
                claims.append(True)
        elif says(working, clause):
            if status in ("employed", "self-employed"):
                claims.append(True)
            elif status in ("unemployed", "retired"):
                claims.append(False)
            elif status == "student" and has(r"\bfull[- ]time\b", clause):
                claims.append(False)  # A part-time job can go with being a student.
    return claims


CLAIMS = {
    "address": address_claims,
    "phone": phone_claims,
    "email": email_claims,
    "device": device_claims,
    "location": location_claims,
    "job": job_claims,
}


def answer(checks, question, reply, reply_date):
    q = normalise(question)
    topics = question_topics(q)
    today = date.fromisoformat(reply_date)
    opening, clauses = split_reply(mark_dates(normalise(reply), today))
    fits = False
    for topic, find_claims in CLAIMS.items():
        claims = find_claims(checks, q, topic in topics, opening, clauses)
        if False in claims:
            return CONTRADICTS
        if True in claims and topic in topics:
            fits = True
    return MATCHES if fits else CANT_CHECK


def checks_from_case(row):
    """Take only the bank's check results from one row of cases.csv."""
    return {k[len("check_"):]: v for k, v in row.items() if k.startswith("check_")}
