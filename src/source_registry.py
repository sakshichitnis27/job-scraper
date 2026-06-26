from __future__ import annotations


STATIC_SOURCE_NAMES = (
    "apple",
    "microsoft",
    "nvidia",
    "amazon_eu",
    "sap",
    "zalando",
    "booking",
    "bolt",
    "deel",
    "supabase",
    "criteo",
    "percona",
    "yahoo",
    "airbnb",
    "gitlab",
    "automattic",
    "canonical",
    "elastic",
    "snowflake",
)

WATCHLIST_SOURCE_NAMES = (
    "personio",
    "duckduckgo",
    "venmo",
    "coinbase",
    "temporal",
    "byborgenterprises",
    "epilot",
    "eurowings",
    "exness",
    "freeletics",
    "grape",
    "hellobetter",
    "iceye",
    "iointeractive",
    "limehome",
    "moneyforward",
    "nimble",
    "novonordisk",
    "odoo",
    "oxa",
    "splashdamage",
    "stockly",
    "sybo",
    "topic",
    "volvocars",
    "doist",
    "hubspot",
    "yelp",
    "shopify",
    "atlassian",
    "github",
)

JOB_PORTAL_SOURCES = (
    "remoteok",
    "remotive",
    "arbeitnow",
    "weworkremotely",
)

WORKDAY_SOURCES: dict[str, tuple[str, str, str]] = {
    "tiket": ("https://tiketdotcom.wd3.myworkdayjobs.com", "tiketdotcom", "Tiket_Careers"),
}

WATCHLIST_WORKDAY_SOURCES: dict[str, tuple[str, str, str]] = {}

ASHBY_SOURCES: dict[str, tuple[str, str]] = {
    "zapier": ("zapier", "https://jobs.ashbyhq.com/zapier/"),
    "pleo": ("pleo", "https://jobs.ashbyhq.com/pleo/"),
    "buffer": ("buffer", "https://jobs.ashbyhq.com/buffer/"),
}

WATCHLIST_ASHBY_SOURCES: dict[str, tuple[str, str]] = {
    "temporal": ("temporal", "https://jobs.ashbyhq.com/temporal/"),
}

SMARTRECRUITERS_SOURCES: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "deliveryhero": ("DeliveryHero", "https://careers.smartrecruiters.com/DeliveryHero", ("Germany", "Berlin")),
    "visa": ("visa", "https://careers.smartrecruiters.com/visa", ()),
    "wise": ("Wise", "https://careers.smartrecruiters.com/Wise", ()),
}

LEVER_SOURCES: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "spotify": ("spotify", "https://www.lifeatspotify.com/jobs?l=stockholm", ("Stockholm", "Sweden")),
    "mistral": ("mistral", "https://jobs.lever.co/mistral/", ()),
}

GREENHOUSE_BOARDS: dict[str, str] = {
    "adyen": "adyen",
    "affirm": "affirm",
    "agoda": "agoda",
    "airtable": "airtable",
    "algolia": "algolia",
    "anthropic": "anthropic",
    "asana": "asana",
    "block": "block",
    "brex": "brex",
    "calendly": "calendly",
    "celonis": "celonis",
    "chime": "chime",
    "circleci": "circleci",
    "clickhouse": "clickhouse",
    "cloudflare": "cloudflare",
    "cockroachlabs": "cockroachlabs",
    "couchbase": "couchbaseinc",
    "commercetools": "commercetools",
    "contentful": "contentful",
    "databricks": "databricks",
    "datadog": "datadog",
    "dataiku": "dataiku",
    "discord": "discord",
    "doordash": "doordashusa",
    "dremio": "dremio",
    "dropbox": "dropbox",
    "duolingo": "duolingo",
    "figma": "figma",
    "getyourguide": "getyourguide",
    "gocardless": "gocardless",
    "grafana": "grafanalabs",
    "groww": "groww",
    "instacart": "instacart",
    "intercom": "intercom",
    "jfrog": "jfrog",
    "launchdarkly": "launchdarkly",
    "luno": "luno",
    "lyft": "lyft",
    "mattermost": "mattermost",
    "mercari": "mercari",
    "mirakl": "mirakl",
    "mongodb": "mongodb",
    "monzo": "monzo",
    "mozilla": "mozilla",
    "n26": "n26",
    "nebius": "nebius",
    "neo4j": "neo4j",
    "netlify": "netlify",
    "okta": "okta",
    "paypay": "paypay",
    "phonepe": "phonepe",
    "pinterest": "pinterest",
    "planetscale": "planetscale",
    "postman": "postman",
    "reddit": "reddit",
    "remote": "remotecom",
    "robinhood": "robinhood",
    "roblox": "roblox",
    "slice": "slice",
    "stripe": "stripe",
    "sumup": "sumup",
    "tailscale": "tailscale",
    "thoughtworks": "thoughtworks",
    "tines": "tines",
    "traderepublic": "traderepublic",
    "truelayer": "truelayer",
    "twilio": "twilio",
    "typeform": "typeform",
    "vercel": "vercel",
    "webflow": "webflow",
    "wolt": "wolt",
}

WATCHLIST_GREENHOUSE_BOARDS: dict[str, str] = {
    "coinbase": "coinbase",
}

GREENHOUSE_LOCATION_SCOPES: dict[str, tuple[str, ...]] = {
    "datadog": ("France", "Paris"),
}

SOURCE_ORDER = tuple(
    dict.fromkeys(
        (
            *STATIC_SOURCE_NAMES,
            *ASHBY_SOURCES,
            *LEVER_SOURCES,
            *SMARTRECRUITERS_SOURCES,
            *WORKDAY_SOURCES,
            *JOB_PORTAL_SOURCES,
            *GREENHOUSE_BOARDS,
            *WATCHLIST_SOURCE_NAMES,
        )
    )
)
