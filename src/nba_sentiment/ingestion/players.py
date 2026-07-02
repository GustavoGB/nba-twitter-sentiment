"""Scrape the full NBA player list (port of the legacy get_players.py)."""

from __future__ import annotations

import json
from pathlib import Path

PLAYERS_URL = "https://stats.nba.com/players/list/"


def reorder_name(listed: str) -> str:
    """'Abdul-Jabbar, Kareem' -> 'Kareem Abdul-Jabbar'."""
    if "," not in listed:
        return listed.strip()
    last, first = (part.strip() for part in listed.split(",", 1))
    return f"{first} {last}"


def scrape_player_names(headless: bool = True) -> list[str]:
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
    except ImportError as exc:
        raise ImportError('Install the ingestion extra: pip install ".[ingestion]"') from exc

    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    driver = webdriver.Chrome(options=options)
    try:
        driver.get(PLAYERS_URL)
        driver.implicitly_wait(10)
        # Include historical players, not just the current season.
        driver.find_element(By.CSS_SELECTOR, "label[for='historic']").click()
        names = [
            reorder_name(el.text)
            for el in driver.find_elements(By.CLASS_NAME, "players-list__name")
            if el.text.strip()
        ]
    finally:
        driver.quit()
    return names


def save_player_names(out_path: Path, headless: bool = True) -> int:
    names = scrape_player_names(headless=headless)
    with open(out_path, "w") as f:
        json.dump(names, f, indent=2)
    return len(names)
