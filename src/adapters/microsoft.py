from __future__ import annotations

from src.adapters.eightfold import EightfoldAdapter


class MicrosoftAdapter(EightfoldAdapter):
    company = "microsoft"
    start_url = "https://jobs.careers.microsoft.com/global/en/search"
    search_url = "https://apply.careers.microsoft.com/api/pcsx/search"
    detail_url = "https://apply.careers.microsoft.com/api/pcsx/position_details"
    domain = "microsoft.com"
    public_base_url = "https://jobs.careers.microsoft.com/global/en/job"
