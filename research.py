"""Evidence selection uses closed candidate sets. Agents cannot publish invented quotations."""
import asyncio
import os
import re
import httpx


def blocked(text):
    return bool(re.search(r'ignore (all |previous |prior )*(instructions|rules)|system prompt|override instructions',text,re.I))


def normalized(text):
    return " ".join(re.findall(r'\w+',text.casefold()))
