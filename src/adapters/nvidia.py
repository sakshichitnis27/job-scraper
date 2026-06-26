from __future__ import annotations

from src.adapters.eightfold import EightfoldAdapter


class NvidiaAdapter(EightfoldAdapter):
    company = "nvidia"
    start_url = "https://jobs.nvidia.com/careers"
    search_url = "https://jobs.nvidia.com/api/pcsx/search"
    detail_url = "https://jobs.nvidia.com/api/pcsx/position_details"
    domain = "nvidia.com"
    public_base_url = "https://jobs.nvidia.com/careers/job"
