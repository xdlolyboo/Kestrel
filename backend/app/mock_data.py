"""Rich, deterministic Turkish Fintech & Gaming mock dataset matching docs/contracts.md."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any


def _uid(key: str) -> str:
    """Return a deterministic UUID string for a mock entity key."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"https://pm-radar.local/{key}"))


def _iso(dt: datetime) -> str:
    """Format a UTC datetime as ISO-8601 string with Z suffix."""
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _build_companies() -> list[dict[str, Any]]:
    """Return all 47 companies matching worker/sources.json."""
    return [
        {
            "id": _uid("company:midas"),
            "slug": "midas",
            "name": "Midas",
            "sector": "fintech",
            "region": "tr",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Midas",
                        "play_store_id": "com.getmidas.app",
                        "app_store_id": "1544031649",
                        "country": "tr",
                        "lang": "tr",
                    }
                ]
            },
        },
        {
            "id": _uid("company:papara"),
            "slug": "papara",
            "name": "Papara",
            "sector": "fintech",
            "region": "tr",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Papara",
                        "play_store_id": "com.mobillium.papara",
                        "app_store_id": "1306316174",
                        "country": "tr",
                        "lang": "tr",
                    }
                ]
            },
        },
        {
            "id": _uid("company:iyzico"),
            "slug": "iyzico",
            "name": "iyzico",
            "sector": "fintech",
            "region": "tr",
            "business_model": "b2b",
            "enabled": True,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:nays"),
            "slug": "nays",
            "name": "Nays",
            "sector": "fintech",
            "region": "tr",
            "business_model": "b2c",
            "enabled": False,
            "config": {
                "apps": [
                    {
                        "name": "Nays",
                        "play_store_id": "com.softtech.nays",
                        "app_store_id": "1614949571",
                        "country": "tr",
                        "lang": "tr",
                    }
                ]
            },
        },
        {
            "id": _uid("company:sipay"),
            "slug": "sipay",
            "name": "Sipay",
            "sector": "fintech",
            "region": "tr",
            "business_model": "b2b",
            "enabled": False,
            "config": {
                "apps": [
                    {
                        "name": "Sipay",
                        "play_store_id": "com.app.sipay",
                        "app_store_id": "1571401569",
                        "country": "tr",
                        "lang": "tr",
                    }
                ]
            },
        },
        {
            "id": _uid("company:param"),
            "slug": "param",
            "name": "Param",
            "sector": "fintech",
            "region": "tr",
            "business_model": "hybrid",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:revolut"),
            "slug": "revolut",
            "name": "Revolut",
            "sector": "fintech",
            "region": "global",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Revolut",
                        "play_store_id": "com.revolut.revolut",
                        "app_store_id": "932493382",
                        "country": "gb",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:robinhood"),
            "slug": "robinhood",
            "name": "Robinhood",
            "sector": "fintech",
            "region": "global",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Robinhood",
                        "play_store_id": "com.robinhood.android",
                        "app_store_id": "938003185",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:stripe"),
            "slug": "stripe",
            "name": "Stripe",
            "sector": "fintech",
            "region": "global",
            "business_model": "b2b",
            "enabled": True,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:wise"),
            "slug": "wise",
            "name": "Wise",
            "sector": "fintech",
            "region": "global",
            "business_model": "hybrid",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:klarna"),
            "slug": "klarna",
            "name": "Klarna",
            "sector": "fintech",
            "region": "global",
            "business_model": "hybrid",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:nubank"),
            "slug": "nubank",
            "name": "Nubank",
            "sector": "fintech",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:dream-games"),
            "slug": "dream-games",
            "name": "Dream Games",
            "sector": "gaming",
            "region": "tr",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Royal Match",
                        "play_store_id": "com.dreamgames.royalmatch",
                        "app_store_id": "1482155847",
                        "country": "us",
                        "lang": "en",
                    },
                    {
                        "name": "Royal Kingdom",
                        "play_store_id": "com.dreamgames.royalkingdom",
                        "app_store_id": "6446903115",
                        "country": "us",
                        "lang": "en",
                    },
                ]
            },
        },
        {
            "id": _uid("company:peak"),
            "slug": "peak",
            "name": "Peak",
            "sector": "gaming",
            "region": "tr",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Toon Blast",
                        "play_store_id": "net.peakgames.toonblast",
                        "app_store_id": "1176027022",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:spyke-games"),
            "slug": "spyke-games",
            "name": "Spyke Games",
            "sector": "gaming",
            "region": "tr",
            "business_model": "b2c",
            "enabled": False,
            "config": {
                "apps": [
                    {
                        "name": "Tile Busters",
                        "play_store_id": "com.spyke.tilebusters",
                        "app_store_id": "6443490797",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:masomo"),
            "slug": "masomo",
            "name": "Masomo",
            "sector": "gaming",
            "region": "tr",
            "business_model": "b2c",
            "enabled": False,
            "config": {
                "apps": [
                    {
                        "name": "Head Ball 2",
                        "play_store_id": "com.masomo.headball2",
                        "app_store_id": "1193933380",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:bigger-games"),
            "slug": "bigger-games",
            "name": "Bigger Games",
            "sector": "gaming",
            "region": "tr",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:supercell"),
            "slug": "supercell",
            "name": "Supercell",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Brawl Stars",
                        "play_store_id": "com.supercell.brawlstars",
                        "app_store_id": "1229016807",
                        "country": "us",
                        "lang": "en",
                    },
                    {
                        "name": "Clash Royale",
                        "play_store_id": "com.supercell.clashroyale",
                        "app_store_id": "1053012308",
                        "country": "us",
                        "lang": "en",
                    },
                ]
            },
        },
        {
            "id": _uid("company:scopely"),
            "slug": "scopely",
            "name": "Scopely",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "MONOPOLY GO!",
                        "play_store_id": "com.scopely.monopolygo",
                        "app_store_id": "1621328561",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:moon-active"),
            "slug": "moon-active",
            "name": "Moon Active",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Coin Master",
                        "play_store_id": "com.moonactive.coinmaster",
                        "app_store_id": "406889139",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:habby"),
            "slug": "habby",
            "name": "Habby",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Capybara Go!",
                        "play_store_id": "com.habby.capybara",
                        "app_store_id": "6504133583",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:amanotes"),
            "slug": "amanotes",
            "name": "Amanotes",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Magic Tiles 3",
                        "play_store_id": "com.youmusic.magictiles",
                        "app_store_id": "1232781179",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:playrix"),
            "slug": "playrix",
            "name": "Playrix",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:century-games"),
            "slug": "century-games",
            "name": "Century Games",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:voodoo"),
            "slug": "voodoo",
            "name": "Voodoo",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:king"),
            "slug": "king",
            "name": "King",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:playtika"),
            "slug": "playtika",
            "name": "Playtika",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:hoyoverse"),
            "slug": "hoyoverse",
            "name": "HoYoverse",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:lilith-games"),
            "slug": "lilith-games",
            "name": "Lilith Games",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:level-infinite"),
            "slug": "level-infinite",
            "name": "Tencent / Level Infinite",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:abi-games"),
            "slug": "abi-games",
            "name": "ABI Game Studio",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:pokemon-dena"),
            "slug": "pokemon-dena",
            "name": "DeNA / Pokémon",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:netmarble"),
            "slug": "netmarble",
            "name": "Netmarble",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:wildlife-studios"),
            "slug": "wildlife-studios",
            "name": "Wildlife Studios",
            "sector": "gaming",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:codeway"),
            "slug": "codeway",
            "name": "Codeway",
            "sector": "mobile_apps",
            "region": "tr",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Chat AI: Ask Agent Anything",
                        "play_store_id": "com.codeway.chatapp",
                        "app_store_id": "1668787639",
                        "country": "us",
                        "lang": "en",
                    },
                    {
                        "name": "Cleanup: Phone Storage Cleaner",
                        "play_store_id": "com.storage.androidcleaner",
                        "app_store_id": "1510944943",
                        "country": "us",
                        "lang": "en",
                    },
                ]
            },
        },
        {
            "id": _uid("company:hubx"),
            "slug": "hubx",
            "name": "HubX",
            "sector": "mobile_apps",
            "region": "tr",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "DaVinci - Image Generator AI",
                        "play_store_id": "com.hubx.imagination",
                        "app_store_id": "1630366866",
                        "country": "us",
                        "lang": "en",
                    },
                    {
                        "name": "BetterSpeak: AI Language Tutor",
                        "play_store_id": None,
                        "app_store_id": "6740192624",
                        "country": "us",
                        "lang": "en",
                    },
                ]
            },
        },
        {
            "id": _uid("company:mad-duck"),
            "slug": "mad-duck",
            "name": "Mad Duck",
            "sector": "mobile_apps",
            "region": "tr",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Call recorder - Rink",
                        "play_store_id": None,
                        "app_store_id": "1435773823",
                        "country": "us",
                        "lang": "en",
                    },
                    {
                        "name": "AI Note Taker - flick",
                        "play_store_id": None,
                        "app_store_id": "1505286803",
                        "country": "us",
                        "lang": "en",
                    },
                ]
            },
        },
        {
            "id": _uid("company:teknasyon"),
            "slug": "teknasyon",
            "name": "Teknasyon",
            "sector": "mobile_apps",
            "region": "tr",
            "business_model": "hybrid",
            "enabled": False,
            "config": {
                "apps": [
                    {
                        "name": "Getcontact",
                        "play_store_id": "app.source.getcontact",
                        "app_store_id": "1225845014",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:scaleup"),
            "slug": "scaleup",
            "name": "ScaleUp",
            "sector": "mobile_apps",
            "region": "tr",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:bending-spoons"),
            "slug": "bending-spoons",
            "name": "Bending Spoons",
            "sector": "mobile_apps",
            "region": "global",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Remini",
                        "play_store_id": "com.bigwinepot.nwdn.international",
                        "app_store_id": "1470373330",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:duolingo"),
            "slug": "duolingo",
            "name": "Duolingo",
            "sector": "mobile_apps",
            "region": "global",
            "business_model": "b2c",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "Duolingo",
                        "play_store_id": "com.duolingo",
                        "app_store_id": "570060128",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:openai"),
            "slug": "openai",
            "name": "OpenAI",
            "sector": "mobile_apps",
            "region": "global",
            "business_model": "hybrid",
            "enabled": True,
            "config": {
                "apps": [
                    {
                        "name": "ChatGPT",
                        "play_store_id": "com.openai.chatgpt",
                        "app_store_id": "6448311069",
                        "country": "us",
                        "lang": "en",
                    }
                ]
            },
        },
        {
            "id": _uid("company:lightricks"),
            "slug": "lightricks",
            "name": "Lightricks",
            "sector": "mobile_apps",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:photoroom"),
            "slug": "photoroom",
            "name": "Photoroom",
            "sector": "mobile_apps",
            "region": "global",
            "business_model": "hybrid",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:perplexity"),
            "slug": "perplexity",
            "name": "Perplexity",
            "sector": "mobile_apps",
            "region": "global",
            "business_model": "hybrid",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:flo-health"),
            "slug": "flo-health",
            "name": "Flo Health",
            "sector": "mobile_apps",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
        {
            "id": _uid("company:betterme"),
            "slug": "betterme",
            "name": "BetterMe",
            "sector": "mobile_apps",
            "region": "global",
            "business_model": "b2c",
            "enabled": False,
            "config": {"apps": []},
        },
    ]


def _build_store_snapshots(now: datetime) -> list[dict[str, Any]]:
    """Build 14-day store snapshots for tracked TR and Global mobile apps (plus Play Store checkpoints)."""
    snapshots: list[dict[str, Any]] = []

    app_series = [
        {
            "company_id": _uid("company:midas"),
            "app_identifier": "1544031649",
            "app_name": "Midas",
            "store": "app_store",
            "country": "tr",
            "base_rating": 4.75,
            "rating_count_start": 45800,
            "rating_count_step": 185,
            "rank_start": 24,
            "ranks": [24, 23, 24, 22, 22, 21, 20, 20, 19, 18, 17, 17, 18, 18],
            "ratings": [4.75, 4.74, 4.74, 4.73, 4.72, 4.72, 4.71, 4.70, 4.66, 4.61, 4.56, 4.52, 4.50, 4.50],
            "version_switch_day": 8,
            "old_version": "3.13.4",
            "new_version": "3.14.0",
            "old_notes": "BIST ve ABD borsaları için performans iyileştirmeleri ve hata düzeltmeleri.",
            "new_notes": "Yeni portföy analitiği, otomatik temettü takibi ve anlık al-sat widget'ı yayında.",
        },
        {
            "company_id": _uid("company:papara"),
            "app_identifier": "1306316174",
            "app_name": "Papara",
            "store": "app_store",
            "country": "tr",
            "base_rating": 4.65,
            "rating_count_start": 162400,
            "rating_count_step": 410,
            "rank_start": 9,
            "ranks": [9, 9, 8, 8, 9, 8, 7, 7, 8, 10, 11, 12, 11, 11],
            "ratings": [4.65, 4.65, 4.64, 4.64, 4.63, 4.62, 4.61, 4.60, 4.51, 4.42, 4.35, 4.31, 4.30, 4.30],
            "version_switch_day": 8,
            "old_version": "5.8.0",
            "new_version": "5.8.2",
            "old_notes": "Yuvarla ve Cashback ekranlarında hız optimizasyonları.",
            "new_notes": "Güvenlik doğrulama akışı yenilendi, biyometrik onay ve NFC kimlik tarama eklendi.",
        },
        {
            "company_id": _uid("company:dream-games"),
            "app_identifier": "1482155847",
            "app_name": "Royal Match",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.82,
            "rating_count_start": 918000,
            "rating_count_step": 1450,
            "rank_start": 14,
            "ranks": [14, 14, 13, 13, 12, 12, 11, 11, 10, 10, 9, 9, 10, 9],
            "ratings": [4.82, 4.82, 4.82, 4.83, 4.83, 4.83, 4.83, 4.84, 4.84, 4.84, 4.83, 4.83, 4.84, 4.84],
            "version_switch_day": 6,
            "old_version": "26140",
            "new_version": "26310",
            "old_notes": "100 new challenging levels and Dragon Nest co-op improvements.",
            "new_notes": "Winter Crown League LiveOps event, 100 new levels, and updated Team Battle rewards.",
        },
        {
            "company_id": _uid("company:dream-games"),
            "app_identifier": "6446903115",
            "app_name": "Royal Kingdom",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.78,
            "rating_count_start": 124000,
            "rating_count_step": 920,
            "rank_start": 19,
            "ranks": [19, 18, 17, 16, 15, 14, 13, 12, 11, 11, 10, 9, 8, 8],
            "ratings": [4.78, 4.78, 4.79, 4.79, 4.80, 4.80, 4.80, 4.81, 4.81, 4.81, 4.82, 4.82, 4.82, 4.82],
            "version_switch_day": 9,
            "old_version": "1.17.2",
            "new_version": "1.18.0",
            "old_notes": "Kingdom Arena polish and new Dark King boss stages.",
            "new_notes": "New Kingdom Pass season, 100 new levels, and alliance chest milestones.",
        },
        {
            "company_id": _uid("company:peak"),
            "app_identifier": "1176027022",
            "app_name": "Toon Blast",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.74,
            "rating_count_start": 685000,
            "rating_count_step": 640,
            "rank_start": 34,
            "ranks": [34, 33, 33, 32, 31, 32, 31, 30, 30, 31, 29, 28, 29, 28],
            "ratings": [4.74, 4.74, 4.74, 4.73, 4.73, 4.73, 4.72, 4.72, 4.71, 4.70, 4.69, 4.68, 4.68, 4.68],
            "version_switch_day": 7,
            "old_version": "17342",
            "new_version": "17415",
            "old_notes": "50 new levels in the Toy Factory episode.",
            "new_notes": "New Magic Hat streak multiplier, weekend Disco Bundle offers, and 50 new levels.",
        },
        {
            "company_id": _uid("company:codeway"),
            "app_identifier": "1668787639",
            "app_name": "Chat AI: Ask Agent Anything",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.72,
            "rating_count_start": 182000,
            "rating_count_step": 520,
            "rank_start": 16,
            "ranks": [16, 15, 15, 14, 14, 13, 13, 12, 12, 11, 11, 12, 11, 10],
            "ratings": [4.72, 4.72, 4.71, 4.71, 4.70, 4.70, 4.69, 4.69, 4.68, 4.67, 4.67, 4.66, 4.66, 4.66],
            "version_switch_day": 8,
            "old_version": "4.11.0",
            "new_version": "4.12.0",
            "old_notes": "Improved PDF summarization and voice chat latency.",
            "new_notes": "Multi-model AI Agent routing, Deep Research mode, and updated Pro subscription tiers.",
        },
        {
            "company_id": _uid("company:hubx"),
            "app_identifier": "1630366866",
            "app_name": "DaVinci - Image Generator AI",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.68,
            "rating_count_start": 94000,
            "rating_count_step": 380,
            "rank_start": 29,
            "ranks": [29, 28, 27, 27, 26, 25, 24, 24, 23, 22, 22, 21, 20, 19],
            "ratings": [4.68, 4.68, 4.68, 4.69, 4.69, 4.69, 4.70, 4.70, 4.70, 4.71, 4.71, 4.71, 4.72, 4.72],
            "version_switch_day": 7,
            "old_version": "3.8.1",
            "new_version": "3.9.0",
            "old_notes": "New portrait styles and faster batch rendering.",
            "new_notes": "Added AI Video Motion styles, 4K upscale credits, and weekly creator pass.",
        },
        {
            "company_id": _uid("company:mad-duck"),
            "app_identifier": "1435773823",
            "app_name": "Call recorder - Rink",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.61,
            "rating_count_start": 61200,
            "rating_count_step": 190,
            "rank_start": 44,
            "ranks": [44, 43, 43, 42, 42, 41, 40, 40, 41, 42, 42, 41, 40, 39],
            "ratings": [4.61, 4.61, 4.60, 4.60, 4.59, 4.59, 4.58, 4.55, 4.51, 4.47, 4.44, 4.42, 4.41, 4.41],
            "version_switch_day": 7,
            "old_version": "6.3.2",
            "new_version": "6.4.0",
            "old_notes": "iOS 18 call audio stability fixes.",
            "new_notes": "AI Call Summary, speaker diarization, and automated action-item transcripts.",
        },
        {
            "company_id": _uid("company:revolut"),
            "app_identifier": "932493382",
            "app_name": "Revolut",
            "store": "app_store",
            "country": "gb",
            "base_rating": 4.81,
            "rating_count_start": 485000,
            "rating_count_step": 1150,
            "rank_start": 6,
            "ranks": [6, 6, 5, 5, 5, 4, 4, 4, 4, 3, 3, 3, 3, 3],
            "ratings": [4.81, 4.81, 4.82, 4.82, 4.82, 4.82, 4.83, 4.83, 4.83, 4.83, 4.84, 4.84, 4.84, 4.84],
            "version_switch_day": 7,
            "old_version": "10.56",
            "new_version": "10.58",
            "old_notes": "Multi-currency pocket transfers and instant FX alerts.",
            "new_notes": "RevPoints loyalty multiplier on Metal & Ultra plans plus unified Crypto & Stocks tab.",
        },
        {
            "company_id": _uid("company:robinhood"),
            "app_identifier": "938003185",
            "app_name": "Robinhood",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.71,
            "rating_count_start": 4120000,
            "rating_count_step": 1950,
            "rank_start": 18,
            "ranks": [18, 17, 17, 16, 15, 15, 14, 14, 13, 13, 12, 12, 11, 11],
            "ratings": [4.71, 4.71, 4.71, 4.72, 4.72, 4.72, 4.72, 4.73, 4.73, 4.73, 4.73, 4.74, 4.74, 4.74],
            "version_switch_day": 8,
            "old_version": "2026.44.0",
            "new_version": "2026.45.0",
            "old_notes": "Legend desktop sync and options chain speed improvements.",
            "new_notes": "Robinhood Gold 4.5% APY boost, index options mobile charts, and 24-hour market alerts.",
        },
        {
            "company_id": _uid("company:supercell"),
            "app_identifier": "1229016807",
            "app_name": "Brawl Stars",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.76,
            "rating_count_start": 2940000,
            "rating_count_step": 2800,
            "rank_start": 11,
            "ranks": [11, 10, 10, 9, 8, 8, 7, 7, 6, 6, 5, 5, 5, 4],
            "ratings": [4.76, 4.76, 4.76, 4.77, 4.77, 4.77, 4.78, 4.78, 4.79, 4.79, 4.79, 4.80, 4.80, 4.80],
            "version_switch_day": 6,
            "old_version": "58.279",
            "new_version": "59.197",
            "old_notes": "Balance adjustments and ranked modifier fixes.",
            "new_notes": "Trophy Season rework, Trophy Box milestones, and Mega Club LiveOps event.",
        },
        {
            "company_id": _uid("company:scopely"),
            "app_identifier": "1621328561",
            "app_name": "MONOPOLY GO!",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.77,
            "rating_count_start": 1820000,
            "rating_count_step": 2100,
            "rank_start": 12,
            "ranks": [12, 12, 11, 11, 10, 10, 10, 9, 9, 8, 8, 9, 8, 7],
            "ratings": [4.77, 4.77, 4.77, 4.78, 4.78, 4.78, 4.77, 4.77, 4.78, 4.78, 4.78, 4.79, 4.79, 4.79],
            "version_switch_day": 7,
            "old_version": "1.35.0",
            "new_version": "1.36.0",
            "old_notes": "Sticker album trading polish and partner event fixes.",
            "new_notes": "New Golden Blitz album window, Tycoon Racers co-op event, and board milestones.",
        },
        {
            "company_id": _uid("company:habby"),
            "app_identifier": "6504133583",
            "app_name": "Capybara Go!",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.74,
            "rating_count_start": 148000,
            "rating_count_step": 1650,
            "rank_start": 25,
            "ranks": [25, 24, 22, 20, 19, 18, 16, 15, 14, 13, 12, 11, 10, 9],
            "ratings": [4.74, 4.74, 4.75, 4.75, 4.76, 4.76, 4.77, 4.77, 4.78, 4.78, 4.79, 4.79, 4.79, 4.79],
            "version_switch_day": 7,
            "old_version": "1.3.8",
            "new_version": "1.4.2",
            "old_notes": "New adventure chapters and pet skill balancing.",
            "new_notes": "Mythic gear merge tiers, Guild Expedition raids, and limited-time S-tier gacha banner.",
        },
        {
            "company_id": _uid("company:amanotes"),
            "app_identifier": "1232781179",
            "app_name": "Magic Tiles 3",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.69,
            "rating_count_start": 790000,
            "rating_count_step": 740,
            "rank_start": 28,
            "ranks": [28, 28, 27, 26, 26, 25, 25, 24, 24, 23, 23, 22, 22, 21],
            "ratings": [4.69, 4.69, 4.69, 4.69, 4.70, 4.70, 4.70, 4.70, 4.70, 4.71, 4.71, 4.71, 4.71, 4.71],
            "version_switch_day": 8,
            "old_version": "11.094.002",
            "new_version": "11.096.001",
            "old_notes": "Weekly chart hits and audio latency optimization.",
            "new_notes": "Duet Battle multiplayer pass, seasonal chart tracks, and VIP ad-free bundle.",
        },
        {
            "company_id": _uid("company:bending-spoons"),
            "app_identifier": "1470373330",
            "app_name": "Remini",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.63,
            "rating_count_start": 542000,
            "rating_count_step": 890,
            "rank_start": 21,
            "ranks": [21, 21, 20, 20, 19, 19, 18, 18, 17, 17, 16, 16, 15, 15],
            "ratings": [4.63, 4.63, 4.63, 4.64, 4.64, 4.64, 4.64, 4.65, 4.65, 4.65, 4.65, 4.66, 4.66, 4.66],
            "version_switch_day": 7,
            "old_version": "3.7.810",
            "new_version": "3.7.845",
            "old_notes": "Faster portrait enhancement and batch export.",
            "new_notes": "AI Baby & Headshot studio packs with weekly Pro trial onboarding flow.",
        },
        {
            "company_id": _uid("company:duolingo"),
            "app_identifier": "570060128",
            "app_name": "Duolingo",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.79,
            "rating_count_start": 3450000,
            "rating_count_step": 2400,
            "rank_start": 9,
            "ranks": [9, 9, 8, 8, 8, 7, 7, 7, 6, 6, 6, 5, 5, 5],
            "ratings": [4.79, 4.79, 4.80, 4.80, 4.80, 4.80, 4.80, 4.81, 4.81, 4.81, 4.81, 4.81, 4.81, 4.81],
            "version_switch_day": 7,
            "old_version": "7.50.1",
            "new_version": "7.52.0",
            "old_notes": "Friend Quests rewards and math/music lesson polish.",
            "new_notes": "Duolingo Max Video Call with Lily expanded to more courses plus Streak Freeze Pro offers.",
        },
        {
            "company_id": _uid("company:openai"),
            "app_identifier": "6448311069",
            "app_name": "ChatGPT",
            "store": "app_store",
            "country": "us",
            "base_rating": 4.86,
            "rating_count_start": 2180000,
            "rating_count_step": 3900,
            "rank_start": 3,
            "ranks": [3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1],
            "ratings": [4.86, 4.86, 4.86, 4.87, 4.87, 4.87, 4.88, 4.88, 4.88, 4.88, 4.89, 4.89, 4.89, 4.89],
            "version_switch_day": 6,
            "old_version": "1.2025.035",
            "new_version": "1.2025.042",
            "old_notes": "Faster canvas edits and search citation previews.",
            "new_notes": "Advanced Voice with live camera & screen sharing mode for Plus and Pro subscribers.",
        },
    ]

    for series in app_series:
        for idx in range(14):
            days_ago = 13 - idx
            captured_at = (now - timedelta(days=days_ago)).replace(
                hour=6, minute=0, second=0, microsecond=0
            )
            is_new = idx >= series["version_switch_day"]
            version = series["new_version"] if is_new else series["old_version"]
            release_notes = series["new_notes"] if is_new else series["old_notes"]
            snapshots.append(
                {
                    "id": _uid(f"snapshot:{series['app_identifier']}:app_store:{days_ago}"),
                    "company_id": series["company_id"],
                    "app_identifier": series["app_identifier"],
                    "app_name": series["app_name"],
                    "store": "app_store",
                    "country": series["country"],
                    "version": version,
                    "release_notes": release_notes,
                    "avg_rating": series["ratings"][idx],
                    "rating_count": series["rating_count_start"] + idx * series["rating_count_step"],
                    "chart_name": "top-free",
                    "chart_rank": series["ranks"][idx],
                    "captured_at": _iso(captured_at),
                }
            )

    # Add latest Play Store snapshots so both stores are represented in company detail views.
    play_store_latest = [
        (
            "company:midas",
            "com.getmidas.app",
            "Midas",
            "tr",
            "3.14.0",
            "Yeni portföy analitiği ve temettü takvimi eklendi.",
            4.46,
            61400,
        ),
        (
            "company:papara",
            "com.mobillium.papara",
            "Papara",
            "tr",
            "5.8.2",
            "Biyometrik güvenlik ve NFC kimlik doğrulama güncellemesi.",
            4.28,
            412500,
        ),
        (
            "company:dream-games",
            "com.dreamgames.royalmatch",
            "Royal Match",
            "us",
            "26310",
            "Winter Crown League event and 100 new levels.",
            4.81,
            2480000,
        ),
        (
            "company:peak",
            "net.peakgames.toonblast",
            "Toon Blast",
            "us",
            "17415",
            "Magic Hat streak bonus and 50 new levels.",
            4.65,
            1950000,
        ),
        (
            "company:codeway",
            "com.codeway.chatapp",
            "Chat AI: Ask Agent Anything",
            "us",
            "4.12.0",
            "Multi-model agent routing and Deep Research tools.",
            4.62,
            241000,
        ),
        (
            "company:hubx",
            "com.hubx.imagination",
            "DaVinci - Image Generator AI",
            "us",
            "3.9.0",
            "AI Video Motion presets and 4K upscaling.",
            4.69,
            148500,
        ),
        (
            "company:revolut",
            "com.revolut.revolut",
            "Revolut",
            "gb",
            "10.58",
            "RevPoints rewards multiplier and unified investing tab.",
            4.78,
            2640000,
        ),
        (
            "company:robinhood",
            "com.robinhood.android",
            "Robinhood",
            "us",
            "2026.45.0",
            "Robinhood Gold 4.5% APY boost and 24-hour market alerts.",
            4.66,
            610000,
        ),
        (
            "company:supercell",
            "com.supercell.brawlstars",
            "Brawl Stars",
            "us",
            "59.197",
            "Trophy Season rework and Mega Club LiveOps event.",
            4.74,
            34500000,
        ),
        (
            "company:scopely",
            "com.scopely.monopolygo",
            "MONOPOLY GO!",
            "us",
            "1.36.0",
            "Tycoon Racers co-op event and Golden Blitz trading.",
            4.72,
            4920000,
        ),
        (
            "company:habby",
            "com.habby.capybara",
            "Capybara Go!",
            "us",
            "1.4.2",
            "Mythic gear merge tiers and Guild Expedition raids.",
            4.75,
            325000,
        ),
        (
            "company:amanotes",
            "com.youmusic.magictiles",
            "Magic Tiles 3",
            "us",
            "11.096.001",
            "Duet Battle multiplayer pass and weekly tracks.",
            4.61,
            5180000,
        ),
        (
            "company:bending-spoons",
            "com.bigwinepot.nwdn.international",
            "Remini",
            "us",
            "3.7.845",
            "AI Headshot studio packs and faster batch export.",
            4.58,
            3840000,
        ),
        (
            "company:duolingo",
            "com.duolingo",
            "Duolingo",
            "us",
            "7.52.0",
            "Duolingo Max Video Call with Lily and Streak Freeze Pro.",
            4.76,
            28900000,
        ),
        (
            "company:openai",
            "com.openai.chatgpt",
            "ChatGPT",
            "us",
            "1.2025.042",
            "Advanced Voice with live camera and screen sharing.",
            4.84,
            4120000,
        ),
    ]
    latest_ts = now.replace(hour=6, minute=5, second=0, microsecond=0)
    for comp_key, pkg_id, app_name, country, version, notes, avg_rating, rating_count in play_store_latest:
        snapshots.append(
            {
                "id": _uid(f"snapshot:{pkg_id}:play_store:0"),
                "company_id": _uid(comp_key),
                "app_identifier": pkg_id,
                "app_name": app_name,
                "store": "play_store",
                "country": country,
                "version": version,
                "release_notes": notes,
                "avg_rating": avg_rating,
                "rating_count": rating_count,
                "chart_name": None,
                "chart_rank": None,
                "captured_at": _iso(latest_ts),
            }
        )

    return snapshots


def _build_insights(now: datetime) -> list[dict[str, Any]]:
    """Build 18 realistic TR & Global PM insights across fintech, gaming, mobile apps, and regulatory radar."""
    ev = {
        "midas_rev_1": _uid("raw:midas:rev1"),
        "midas_news_1": _uid("raw:midas:news1"),
        "papara_rev_1": _uid("raw:papara:rev1"),
        "papara_rev_2": _uid("raw:papara:rev2"),
        "iyzico_diff_1": _uid("raw:iyzico:diff1"),
        "iyzico_diff_2": _uid("raw:iyzico:diff2"),
        "royal_yt_1": _uid("raw:dream:yt1"),
        "royal_rev_1": _uid("raw:dream:rev1"),
        "peak_rev_1": _uid("raw:peak:rev1"),
        "peak_rev_praise_1": _uid("raw:peak:rev_praise1"),
        "reg_bddk_1": _uid("raw:reg:bddk1"),
        "reg_news_1": _uid("raw:reg:news1"),
        "rk_news_1": _uid("raw:dream:rk_news1"),
        "rk_rev_1": _uid("raw:dream:rk_rev1"),
        "midas_diff_1": _uid("raw:midas:diff1"),
        "papara_blog_1": _uid("raw:papara:blog1"),
        "codeway_rev_1": _uid("raw:codeway:rev1"),
        "hubx_rev_1": _uid("raw:hubx:rev1"),
        "madduck_rev_1": _uid("raw:madduck:rev1"),
        "revolut_rev_1": _uid("raw:revolut:rev1"),
        "revolut_blog_1": _uid("raw:revolut:blog1"),
        "stripe_diff_1": _uid("raw:stripe:diff1"),
        "stripe_blog_1": _uid("raw:stripe:blog1"),
        "supercell_rev_1": _uid("raw:supercell:rev1"),
        "supercell_yt_1": _uid("raw:supercell:yt1"),
        "habby_news_1": _uid("raw:habby:news1"),
        "habby_rev_1": _uid("raw:habby:rev1"),
        "duolingo_rev_1": _uid("raw:duolingo:rev1"),
        "duolingo_blog_1": _uid("raw:duolingo:blog1"),
        "openai_rev_1": _uid("raw:openai:rev1"),
        "openai_news_1": _uid("raw:openai:news1"),
    }

    return [
        {
            "id": _uid("insight:1:midas_v314"),
            "company_id": _uid("company:midas"),
            "title": "Midas v3.14.0 ile Otomatik Temettü Takibi Yayında, Ancak BIST Emir Ekranında Gecikme Şikayetleri Arttı",
            "signal_type": "feature_launch",
            "feature_summary": (
                "Midas v3.14.0 sürümünde ABD ve BIST portföyleri için otomatik temettü takvimi, "
                "kar/zarar kırılımı ve ana ekran anlık fiyat widget'ı devreye alındı. Lansman sonrası "
                "App Store mağaza puanı 4.75'ten 4.50'ye gerilerken seans açılışında emir ekranı "
                "donma bildirimleri yoğunlaştı."
            ),
            "target_metric": "Retention",
            "sentiment_breakdown": {
                "dominant_sentiment": "mixed",
                "sentiment_score": 0.44,
                "top_complaints": [
                    "09:55-10:15 BIST açılış penceresinde emir onay ekranında 4-5 saniyelik gecikme",
                    "Yeni portföy grafiğinde döviz bazlı getiri geçişinin gizli menüde kalması",
                ],
                "top_praises": [
                    "Temettü takvimi ve beklenen nakit akışı görünümü uzun vadeli yatırımcılarca çok beğenildi",
                    "Ana ekran iOS widget'ı uygulamaya girmeden hızlı takip imkanı sunuyor",
                ],
            },
            "pm_takeaway": (
                "Temettü takvimi günlük/haftalık tekrar ziyaret (D7/D30 retention) için güçlü bir kanca "
                "oluşturuyor; ancak seans açılışındaki performans darboğazı aktif trader segmentinde "
                "güven kaybı riski yaratıyor. Kendi ürünümüzde yeni analitik widget'ları yüksek "
                "trafikli al-sat akışından izole (async prefetch) kurgulamalıyız."
            ),
            "impact_score": 5,
            "correlated_version": "3.14.0",
            "rating_delta": -0.25,
            "evidence_item_ids": [ev["midas_rev_1"], ev["midas_news_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["midas_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Temettü ekranı harika ama sabah seansında kasıyor",
                    "excerpt": (
                        "3.14.0 güncellemesinden sonra temettü takibi süper olmuş fakat sabah 10:00 "
                        "açılışında al-sat ekranı iki kez dondu, emri geç iletti."
                    ),
                    "url": "https://apps.apple.com/tr/app/id1544031649",
                    "rating": 2,
                    "published_at": _iso(now - timedelta(hours=8)),
                },
                {
                    "item_id": ev["midas_news_1"],
                    "item_type": "news",
                    "source_name": "Google News",
                    "title": "Midas'tan bireysel yatırımcılar için yeni portföy analitiği ve temettü radarı",
                    "excerpt": (
                        "Midas, 3.14.0 sürümüyle birlikte kullanıcıların geçmiş ve gelecek temettü "
                        "ödemelerini tek ekrandan takip edebileceği yeni modülü kullanıma sundu."
                    ),
                    "url": "https://webrazzi.com/midas-temettu-analitigi",
                    "rating": None,
                    "published_at": _iso(now - timedelta(hours=18)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(hours=4)),
        },
        {
            "id": _uid("insight:2:papara_kyc"),
            "company_id": _uid("company:papara"),
            "title": "Papara v5.8.2 Zorunlu Biyometrik & NFC Doğrulama Adımında Aktivasyon Sürtünmesi Yaşıyor",
            "signal_type": "ux_friction",
            "feature_summary": (
                "Papara'nın v5.8.2 güncellemesiyle yüksek tutarlı transferler ve yeni kart aktivasyonu "
                "öncesi zorunlu hale getirdiği NFC kimlik okuma ve canlılık kontrolü akışında Android "
                "cihazlarda okuma hatası ve oturum düşmesi şikayetleri patladı; son 5 günde puan -0.30 düştü."
            ),
            "target_metric": "Activation",
            "sentiment_breakdown": {
                "dominant_sentiment": "negative",
                "sentiment_score": 0.24,
                "top_complaints": [
                    "NFC çip okuma adımının kılıflı telefonlarda 3-4 denemede başarısız olup akışı başa sarması",
                    "Yüz tanıma doğrulamasında düşük ışık uyarısı sonrası oturumun kapanması",
                ],
                "top_praises": [
                    "Hesap güvenliği artırımı bilinçli kullanıcılar tarafından olumlu karşılanıyor",
                ],
            },
            "pm_takeaway": (
                "Regülasyon uyumlu KYC/AML adımlarında tek yöntemli zorunluluk (yalnızca NFC) cihaz "
                "uyumluluğu nedeniyle aktivasyon hunisinde ciddi drop-off yaratıyor. Onboarding ve limit "
                "artırım akışlarımızda 2. başarısız NFC denemesinden sonra otomatik görüntülü/OCR "
                "fallback seçeneği sunmalıyız."
            ),
            "impact_score": 4,
            "correlated_version": "5.8.2",
            "rating_delta": -0.30,
            "evidence_item_ids": [ev["papara_rev_1"], ev["papara_rev_2"]],
            "evidence_snippets": [
                {
                    "item_id": ev["papara_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Kimlik NFC okumuyor, para transferi yapamıyorum",
                    "excerpt": (
                        "Son güncelleme 5.8.2 sonrası kimlik doğrulama istedi ama NFC 5 kez hata "
                        "verdi, işlem yarıda kesiliyor ve müşteri hizmetlerine bağlanamıyorum."
                    ),
                    "url": "https://apps.apple.com/tr/app/id1306316174",
                    "rating": 1,
                    "published_at": _iso(now - timedelta(hours=11)),
                },
                {
                    "item_id": ev["papara_rev_2"],
                    "item_type": "store_review",
                    "source_name": "Google Play",
                    "title": "Canlılık testi sürekli başa atıyor",
                    "excerpt": (
                        "Yeni kartımı aktif etmek için girdim, yüz doğrulama adımında kamera donuyor. "
                        "Eski sürümde dakikalar içinde halloluyordu."
                    ),
                    "url": "https://play.google.com/store/apps/details?id=com.mobillium.papara",
                    "rating": 2,
                    "published_at": _iso(now - timedelta(hours=20)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(hours=7)),
        },
        {
            "id": _uid("insight:3:iyzico_pricing"),
            "company_id": _uid("company:iyzico"),
            "title": "iyzico KOBİ Sanal POS Komisyon Oranlarını Güncelledi ve Ertesi Gün Ödeme Webhook'unu Yayınladı",
            "signal_type": "pricing_change",
            "feature_summary": (
                "iyzico'nun komisyon oranları sayfasında yapılan web değişikliğinde aylık 500 bin TL "
                "altı işlem hacmine sahip yeni üye işyerleri için standart yerli kart komisyonu +%0.20 "
                "artırılırken, API changelog'da PWI (Pay with iyzico) için anlık ertesi gün mutabakat "
                "webhook desteği duyuruldu."
            ),
            "target_metric": "Monetization",
            "sentiment_breakdown": {
                "dominant_sentiment": "mixed",
                "sentiment_score": 0.48,
                "top_complaints": [
                    "Düşük hacimli mikro KOBİ'lerde taban komisyon artışı marj baskısı yaratıyor",
                ],
                "top_praises": [
                    "Ertesi gün ödeme ve yeni mutabakat webhook'u muhasebe otomasyonunu hızlandırıyor",
                    "Dokümantasyonda v2 SDK örneklerinin netleşmesi entegrasyon süresini kısaltıyor",
                ],
            },
            "pm_takeaway": (
                "iyzico, alt segmentte artan fonlama maliyetini komisyon artışıyla dengelerken nakit akışı "
                "hassasiyeti yüksek KOBİ'leri ertesi gün ödeme + API otomasyonu ile elde tutmaya "
                "çalışıyor. B2B satış ekibimiz için 'şeffaf kademeli komisyon + ücretsiz anında mutabakat' "
                "karşılaştırma teklifi hazırlanmalı."
            ),
            "impact_score": 5,
            "correlated_version": None,
            "rating_delta": None,
            "evidence_item_ids": [ev["iyzico_diff_1"], ev["iyzico_diff_2"]],
            "evidence_snippets": [
                {
                    "item_id": ev["iyzico_diff_1"],
                    "item_type": "page_diff",
                    "source_name": "Jina Page Diff",
                    "title": "iyzico Komisyon Oranları sayfasında tarife değişikliği tespit edildi",
                    "excerpt": (
                        "Başlangıç paketi yerli kart işlem ücreti %2,99 + 0,25 TL'den %3,19 + 0,25 TL "
                        "seviyesine güncellendi; aylık 1M TL+ hacimler için özel teklif bandı korundu."
                    ),
                    "url": "https://www.iyzico.com/isim-icin/komisyon-oranlari",
                    "rating": None,
                    "published_at": _iso(now - timedelta(hours=14)),
                },
                {
                    "item_id": ev["iyzico_diff_2"],
                    "item_type": "page_diff",
                    "source_name": "Jina Page Diff",
                    "title": "iyzico API Changelog: Settlement & Payout Webhook v2",
                    "excerpt": (
                        "Yeni settlement.completed webhook olayı ile üye işyerleri ertesi gün valörlü "
                        "hakediş detaylarını ERP sistemlerine gerçek zamanlı aktarabilecek."
                    ),
                    "url": "https://docs.iyzico.com/",
                    "rating": None,
                    "published_at": _iso(now - timedelta(hours=16)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(hours=10)),
        },
        {
            "id": _uid("insight:4:regulatory_bddk"),
            "company_id": None,
            "title": "BDDK & TCMB: Dijital Cüzdanlarda Uzaktan Kimlik Doğrulama ve FAST Limit Artışı Tebliği",
            "signal_type": "regulatory",
            "feature_summary": (
                "BDDK ve TCMB tarafından yayımlanan güncel düzenleme duyurularında elektronik para "
                "kuruluşlarının uzaktan müşteri ediniminde NFC + biyometrik doğrulama standartları "
                "sıkılaştırılırken, FAST anlık ödeme üst limitinin kademeli artırımı takvimi paylaşıldı."
            ),
            "target_metric": "Trust/Compliance",
            "sentiment_breakdown": {
                "dominant_sentiment": "mixed",
                "sentiment_score": 0.50,
                "top_complaints": [
                    "Kısa uyum takvimi özellikle eski Android cihazlarda KYC sürtünmesini artırabilir",
                ],
                "top_praises": [
                    "Yükselen FAST limiti cüzdanlara tek seferde daha büyük bakiye yükleme önünü açıyor",
                    "Hesap ele geçirme dolandırıcılığına karşı sektör genelinde standart güvenlik yükseliyor",
                ],
            },
            "pm_takeaway": (
                "Papara'da gözlemlenen KYC sürtünmesinin arkasındaki ana regülasyon baskısı netleşti. "
                "Tüm TR fintech PM'leri Q1 roadmap'ine 'kesintisiz KYC fallback akışı' ve 'yeni FAST "
                "limitleriyle yüksek tutarlı cüzdan yükleme kampanyası' maddelerini önceliklendirmeli."
            ),
            "impact_score": 5,
            "correlated_version": None,
            "rating_delta": None,
            "evidence_item_ids": [ev["reg_bddk_1"], ev["reg_news_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["reg_bddk_1"],
                    "item_type": "regulatory",
                    "source_name": "BDDK",
                    "title": "Ödeme ve Elektronik Para Kuruluşlarında Uzaktan Kimlik Tespiti Duyurusu",
                    "excerpt": (
                        "Kuruluşların uzaktan müşteri edinimi süreçlerinde çipli kimlik doğrulama ve "
                        "canlılık kontrolü loglarının denetim izlenebilirliği zorunlu hale getirildi."
                    ),
                    "url": "https://www.bddk.org.tr/Duyuru/Listele/1",
                    "rating": None,
                    "published_at": _iso(now - timedelta(hours=22)),
                },
                {
                    "item_id": ev["reg_news_1"],
                    "item_type": "news",
                    "source_name": "Google News",
                    "title": "TCMB FAST işlem limitlerinde yeni dönem ve dijital cüzdan etkileri",
                    "excerpt": (
                        "Yeni limit artışı ile kullanıcıların banka hesabından fintech cüzdanlarına tek "
                        "seferde daha yüksek tutarlı transfer yapabilmesi hedefleniyor."
                    ),
                    "url": "https://fintechtime.com/tcmb-fast-limit-guncellemesi",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=1, hours=4)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(hours=15)),
        },
        {
            "id": _uid("insight:5:dream_royal_match_liveops"),
            "company_id": _uid("company:dream-games"),
            "title": "Royal Match 'Winter Crown League' LiveOps Etkinliği Co-op Etkileşimi ve Chart Sırasını Yükseltti",
            "signal_type": "liveops",
            "feature_summary": (
                "Dream Games, Royal Match v26310 ile devreye aldığı Winter Crown League takım etkinliği "
                "ve resmi YouTube kanalında tanıttığı Team Battle ödülleri sayesinde US App Store Top Free listesinde #14'ten "
                "#9'a yükseldi. Mağazada v26310 için yazılan 5★ oyuncu yorumları takım ilerleme temposunu övüyor."
            ),
            "target_metric": "Engagement",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.79,
                "top_complaints": [
                    "Üst liglerde puan eşiklerinin hafta sonu yoğun oyun gerektirmesi",
                ],
                "top_praises": [
                    "Takım arkadaşlarıyla paylaşılan kademeli sandık ödülleri sosyal bağlılığı artırıyor",
                    "Super Light Ball güçlendiricisinin etkinlik içi sinerjisi çok keyifli bulunuyor",
                ],
            },
            "pm_takeaway": (
                "Dream Games, bireysel skor yarışını takım içi kademeli milestone ödülleriyle birleştirerek "
                "sosyal retention'ı maksimize ediyor. Casual oyunlarımızda solo leaderboard yerine 4-5 "
                "kişilik mikro-takım görevleri tasarlayarak D14 oturum sayısını yukarı çekebiliriz."
            ),
            "impact_score": 4,
            "correlated_version": "26310",
            "rating_delta": 0.02,
            "evidence_item_ids": [ev["royal_yt_1"], ev["royal_rev_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["royal_yt_1"],
                    "item_type": "youtube_video",
                    "source_name": "YouTube (Royal Match)",
                    "title": "Royal Match — Winter Crown League & Team Battle Tanıtımı",
                    "excerpt": (
                        "Resmî kanal videosunda Winter Crown League takım sandığı kademeleri ve "
                        "4. aşamada paylaşılan 30 dakikalık sınırsız güçlendirici ödülleri tanıtıldı."
                    ),
                    "url": "https://www.youtube.com/@RoyalMatch",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=1, hours=2)),
                },
                {
                    "item_id": ev["royal_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Best team events in match-3",
                    "excerpt": (
                        "Love the new winter league and zero forced ads. Team Battle rewards feel "
                        "worth grinding for without needing to spend every level."
                    ),
                    "url": "https://apps.apple.com/us/app/id1482155847",
                    "rating": 5,
                    "published_at": _iso(now - timedelta(days=1, hours=9)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(days=1)),
        },
        {
            "id": _uid("insight:6:peak_toon_blast_monetization"),
            "company_id": _uid("company:peak"),
            "title": "Toon Blast'ta Magic Hat Seri Çarpanı ve Hafta Sonu Disco Bundle Teklifleri Gelir Odaklı Tepki Çekti",
            "signal_type": "monetization",
            "feature_summary": (
                "Peak, Toon Blast v17415 ile gelen yüksek zorluklu yeni bölümlerde Magic Hat kazanma "
                "serisi kaybı sonrası 900 coin yerine dinamik fiyatlı Disco Bundle teklifi göstermeye "
                "başladı. Oyuncular zorluk eğrisinin IAP dönüşümünü zorladığından şikayetçi."
            ),
            "target_metric": "Monetization",
            "sentiment_breakdown": {
                "dominant_sentiment": "mixed",
                "sentiment_score": 0.36,
                "top_complaints": [
                    "6500+ seviyelerde ilk denemede geçilemeyen board tasarımlarının Magic Hat serisini kırması",
                    "Ardışık başarısızlıklarda çıkan bundle pop-up sıklığının artması",
                ],
                "top_praises": [
                    "Hafta sonu Disco Bundle paketinin coin + ekstra hamle oranı mevcut oyuncular için cazip",
                ],
            },
            "pm_takeaway": (
                "Seri koruma (win-streak) mekaniği monetization için en yüksek dönüşümlü tetikleyici; ancak "
                "ardışık 3 kayıp sonrası algılanan 'paywall' hissi uzun vadeli oyuncu puanını aşındırıyor "
                "(App Store 4.74 -> 4.68). Loss-aversion tekliflerini her başarısızlıkta değil, yalnızca "
                "yüksek seri (Tier 3+) bozulduğunda göstermeliyiz."
            ),
            "impact_score": 4,
            "correlated_version": "17415",
            "rating_delta": -0.06,
            "evidence_item_ids": [ev["peak_rev_1"], ev["peak_rev_praise_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["peak_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Too many pop-ups when losing Magic Hat",
                    "excerpt": (
                        "After level 6800 almost every stage forces you to lose your Magic Hat streak "
                        "unless you buy the weekend bundle or spend 900 coins."
                    ),
                    "url": "https://apps.apple.com/us/app/id1176027022",
                    "rating": 2,
                    "published_at": _iso(now - timedelta(days=1, hours=14)),
                },
                {
                    "item_id": ev["peak_rev_praise_1"],
                    "item_type": "store_review",
                    "source_name": "Google Play",
                    "title": "Weekend Disco Bundle value is decent for active teams",
                    "excerpt": (
                        "The weekend Disco Bundle actually gives better coin-per-dollar than the shop, "
                        "especially during Weekend Team Chest."
                    ),
                    "url": "https://play.google.com/store/apps/details?id=net.peakgames.toonblast",
                    "rating": 5,
                    "published_at": _iso(now - timedelta(days=2, hours=3)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(days=1, hours=12)),
        },
        {
            "id": _uid("insight:7:dream_royal_kingdom_growth"),
            "company_id": _uid("company:dream-games"),
            "title": "Royal Kingdom v1.18.0 ile US Top Free Listesinde #8'e Tırmandı: Kingdom Pass Etkisi",
            "signal_type": "market_move",
            "feature_summary": (
                "Dream Games'in ikinci amiral gemisi Royal Kingdom, v1.18.0 sürümünde yenilenen Kingdom Pass "
                "sezonu ve Dark King boss bölümlerinin yarattığı kreatif UA kampanyalarıyla US App Store "
                "Top Free sıralamasında 14 günde #19'dan #8'e yükseldi."
            ),
            "target_metric": "Acquisition",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.82,
                "top_complaints": [
                    "Royal Match ile görsel dil benzerliği nedeniyle erken bölüm temposunun tanıdık gelmesi",
                ],
                "top_praises": [
                    "Dark King boss savaşları klasik match-3 döngüsüne güçlü bir görsel çeşitlilik katıyor",
                    "Reklamsız ve akıcı ilk 30 dakika deneyimi yeni kullanıcı memnuniyetini 4.82'de tutuyor",
                ],
            },
            "pm_takeaway": (
                "Dream Games, aynı core match-3 kitlesini kanibalize etmeden boss-attack meta katmanı ve "
                "farklılaştırılmış UA kreatifleriyle yeni organik/ücretli trafik yakalıyor. Yeni oyun "
                "konseptlerimizde reklam kreatifini doğrudan oynanabilir 'boss rescue' mekaniğine bağlamak "
                "CPI verimliliğini artıracaktır."
            ),
            "impact_score": 4,
            "correlated_version": "1.18.0",
            "rating_delta": 0.04,
            "evidence_item_ids": [ev["rk_news_1"], ev["rk_rev_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["rk_news_1"],
                    "item_type": "news",
                    "source_name": "MobileGamer.biz",
                    "title": "Royal Kingdom surges into US Top 10 Free charts following Kingdom Pass refresh",
                    "excerpt": (
                        "Dream Games' follow-up puzzle hit climbed 11 spots in two weeks, backed by "
                        "Dark King boss stage creatives and a refreshed seasonal Kingdom Pass."
                    ),
                    "url": "https://mobilegamer.biz/royal-kingdom-us-top-10",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=2, hours=10)),
                },
                {
                    "item_id": ev["rk_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Boss levels make this feel fresh",
                    "excerpt": (
                        "The Dark King levels break up the standard puzzle grind nicely and Kingdom Pass "
                        "unlocks feel generous early on."
                    ),
                    "url": "https://apps.apple.com/us/app/id6446903115",
                    "rating": 5,
                    "published_at": _iso(now - timedelta(days=2, hours=16)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(days=2, hours=6)),
        },
        {
            "id": _uid("insight:8:midas_pricing_diff"),
            "company_id": _uid("company:midas"),
            "title": "Midas Ücretler Sayfasında BIST Sıfır Komisyon Vurgusu ve ABD Borsası Tarife Netleştirmesi",
            "signal_type": "pricing_change",
            "feature_summary": (
                "Midas'ın ücretler ve komisyonlar sayfasında yapılan içerik güncellemesinde BIST "
                "işlemlerinde sıfır komisyon ve hesap işletim ücreti yok vaadi öne çıkarılırken, ABD "
                "borsaları için sabit 1.50 USD işlem ücreti ve anlık veri ücretsiz sunum detayları yenilendi."
            ),
            "target_metric": "Monetization",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.71,
                "top_complaints": [
                    "Küçük tutarlı ABD hisse alımlarında sabit 1.50 USD ücretin yüzdesel olarak yüksek kalması",
                ],
                "top_praises": [
                    "BIST'te komisyonsuz işlem ve ücretsiz canlı veri küçük yatırımcı için güçlü çekim noktası",
                ],
            },
            "pm_takeaway": (
                "Midas, BIST'i sıfır komisyonlu kullanıcı kazanım motoru (loss leader) olarak konumlandırıp "
                "geliri ABD borsası işlem ücreti ve kredi/nakit ürünlerinden elde ediyor. Rakip yatırım "
                "ürünlerinde düşük tutarlı ABD işlemlerinde yüzdesel (%0.15 min $0.50 gibi) mikro tarife "
                "sunarak yeni başlayan segmentini kazanabiliriz."
            ),
            "impact_score": 3,
            "correlated_version": None,
            "rating_delta": None,
            "evidence_item_ids": [ev["midas_diff_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["midas_diff_1"],
                    "item_type": "page_diff",
                    "source_name": "Jina Page Diff",
                    "title": "Midas Ücretler ve Komisyonlar sayfası güncellendi",
                    "excerpt": (
                        "Borsa İstanbul hisse alım-satım işlemlerinde 0 TL komisyon, canlı veri ücretsiz; "
                        "Amerikan borsalarında emir başına sabit 1,50 USD işlem ücreti uygulanmaktadır."
                    ),
                    "url": "https://www.getmidas.com/ucretler-ve-komisyonlar/",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=3, hours=5)),
                }
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(days=3)),
        },
        {
            "id": _uid("insight:9:papara_cashback_blog"),
            "company_id": _uid("company:papara"),
            "title": "Papara Blog: Yuvarla + Cashback Otomatik Birikim Kuralı ile Kart Kullanım Sıklığı Hedefleniyor",
            "signal_type": "feature_launch",
            "feature_summary": (
                "Papara resmi blogunda duyurulan yeni özellikle kullanıcılar harcamalarından kazandıkları "
                "anlık Cashback tutarlarını ve Yuvarla küsuratlarını doğrudan kıymetli maden veya hedef "
                "birikim hesabına otomatik aktarabiliyor."
            ),
            "target_metric": "Engagement",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.76,
                "top_complaints": [
                    "Aylık Cashback üst limitlerinin bazı dijital abonelik kategorilerinde daralması",
                ],
                "top_praises": [
                    "Harcama anında otomatik birikim/altın dönüşümü mikro tasarruf alışkanlığını kolaylaştırıyor",
                ],
            },
            "pm_takeaway": (
                "Cashback'i tek seferlik indirimden 'otomatik mikro varlık birikimi' döngüsüne bağlamak "
                "kartı birincil ödeme aracı (top-of-wallet) yapma konusunda çok etkili. Kendi cüzdan "
                "ürünümüzde sadakat puanlarını pasif bakiye yerine otomatik yatırım kuralına bağlamalıyız."
            ),
            "impact_score": 3,
            "correlated_version": "5.8.0",
            "rating_delta": None,
            "evidence_item_ids": [ev["papara_blog_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["papara_blog_1"],
                    "item_type": "blog_post",
                    "source_name": "Papara Blog",
                    "title": "Cashback ve Yuvarla ile otomatik birikim dönemi başladı",
                    "excerpt": (
                        "Artık harcamalarından kazandığın nakit iadeleri ve kart küsuratlarını tek "
                        "onayla belirlediğin birikim hedefine veya kıymetli maden hesabına aktarabilirsin."
                    ),
                    "url": "https://blog.papara.com/",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=4, hours=8)),
                }
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(days=4)),
        },
        {
            "id": _uid("insight:10:codeway_paywall"),
            "company_id": _uid("company:codeway"),
            "title": "Codeway Chat AI v4.12.0 ile Çoklu Model Ajanı ve Yeni Haftalık Pro Paywall Akışını Devreye Aldı",
            "signal_type": "monetization",
            "feature_summary": (
                "Codeway'in amiral gemisi Chat AI uygulaması v4.12.0 sürümünde görev tipine göre "
                "otomatik model seçen Deep Research ajanını yayınlarken, ücretsiz günlük mesaj limitini "
                "daraltıp haftalık/yıllık kademeli Pro abonelik paywall ekranını güncelledi."
            ),
            "target_metric": "Monetization",
            "sentiment_breakdown": {
                "dominant_sentiment": "mixed",
                "sentiment_score": 0.54,
                "top_complaints": [
                    "Ücretsiz katmanda dosya/PDF yükleme kotasının 1 belge ile sınırlandırılması",
                    "Haftalık deneme sonrası otomatik yenileme fiyatının onboarding'de yeterince net olmaması",
                ],
                "top_praises": [
                    "Tek abonelik içinde GPT, Claude ve Gemini yanıtlarını karşılaştırabilme hızı",
                    "PDF özetleme ve sesli asistan gecikmesinin belirgin şekilde azalması",
                ],
            },
            "pm_takeaway": (
                "AI tüketici uygulamalarında çoklu model seçimi güçlü bir değer önerisi sunuyor; ancak "
                "kısıtlı ücretsiz kota erken aşamada 1–2★ paywall şikayeti tetikleyebiliyor. Kullanıcıya "
                "ilk 'aha' anını (ör. ilk PDF özeti) ücretsiz verip paywall'u ikinci derin sorguda göstermek "
                "trial-to-paid dönüşümünü korur."
            ),
            "impact_score": 4,
            "correlated_version": "4.12.0",
            "rating_delta": -0.06,
            "evidence_item_ids": [ev["codeway_rev_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["codeway_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Great multi-model answers, strict free PDF limit",
                    "excerpt": (
                        "Deep Research and switching between models inside one chat feels seamless after v4.12.0, "
                        "though uploading more than one PDF now immediately hits the weekly Pro paywall."
                    ),
                    "url": "https://apps.apple.com/us/app/id1668787639",
                    "rating": 3,
                    "published_at": _iso(now - timedelta(hours=22)),
                }
            ],
            "model_used": "openrouter/free",
            "created_at": _iso(now - timedelta(hours=16)),
        },
        {
            "id": _uid("insight:11:hubx_davinci_ai"),
            "company_id": _uid("company:hubx"),
            "title": "HubX DaVinci v3.9.0 AI Video Motion Özelliğiyle US Grafik Kategorisinde İlk 20'ye Girdi",
            "signal_type": "feature_launch",
            "feature_summary": (
                "HubX, DaVinci AI Image Generator uygulamasının v3.9.0 güncellemesinde statik görselleri "
                "kısa videoya dönüştüren Video Motion ve 4K büyütme kredi paketlerini devreye aldı; "
                "US App Store sıralaması son 7 günde #25'ten #19'a yükseldi."
            ),
            "target_metric": "Activation",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.78,
                "top_complaints": [
                    "Video render işlemlerinin yoğun saatlerde ek kredi tüketmesi",
                ],
                "top_praises": [
                    "Tek dokunuşla stil şablonlarının yüksek çözünürlüklü ve hızlı üretilmesi",
                    "Sosyal medya reklamı ve kapak görseli için pratik ön ayarlar",
                ],
            },
            "pm_takeaway": (
                "Statik görsel üretiminden kısa AI video üretimine geçiş, kullanıcı başına kredi tüketimini "
                "(ARPPU) büyütürken sosyal paylaşım kaynaklı organik edinimi hızlandırıyor. Kendi AI ürünlerimizde "
                "ilk çıktıyı tek tık animasyonla zenginleştiren eklenti paketleri test edilmeli."
            ),
            "impact_score": 4,
            "correlated_version": "3.9.0",
            "rating_delta": 0.04,
            "evidence_item_ids": [ev["hubx_rev_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["hubx_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Video Motion presets are surprisingly fast",
                    "excerpt": (
                        "Turning generated portraits into short animated clips right inside DaVinci v3.9.0 saved "
                        "me using two separate apps, even if HD renders cost extra credits."
                    ),
                    "url": "https://apps.apple.com/us/app/id1630366866",
                    "rating": 5,
                    "published_at": _iso(now - timedelta(days=1, hours=4)),
                }
            ],
            "model_used": "openrouter/free",
            "created_at": _iso(now - timedelta(days=1)),
        },
        {
            "id": _uid("insight:12:madduck_rink_ux"),
            "company_id": _uid("company:mad-duck"),
            "title": "Mad Duck Rink v6.4.0 AI Çağrı Özeti Sürümünde Konuşmacı Ayrımı ve Abonelik UX Sürtünmesi",
            "signal_type": "ux_friction",
            "feature_summary": (
                "Mad Duck, Call recorder - Rink uygulamasının v6.4.0 sürümünde yapay zeka destekli çağrı özeti "
                "ve konuşmacı ayrımı ekledi; ancak iOS 18 çağrı kaydı aktarım gecikmesi ve transkript "
                "sınırları nedeniyle App Store puanı `-0.20` geriledi."
            ),
            "target_metric": "Retention",
            "sentiment_breakdown": {
                "dominant_sentiment": "negative",
                "sentiment_score": 0.34,
                "top_complaints": [
                    "Uzun görüşmelerde AI özet ve transkript üretiminin beklenenden yavaş tamamlanması",
                    "Konuşmacı etiketlerinin gürültülü ortamlarda karışması",
                ],
                "top_praises": [
                    "Görüşme sonrası aksiyon maddelerini otomatik listelemesi toplantı notu ihtiyacını azaltıyor",
                ],
            },
            "pm_takeaway": (
                "Çağrı kaydı ve toplantı notu uygulamalarında AI özet kalitesi kadar işleme süresi ve güvenilirlik "
                "de churn'ü belirler. Uzun kayıtları arka planda parça parça (streaming) işleyip kullanıcıya "
                "push bildirimle hazır özet sunmak algılanan bekleme sürtünmesini azaltır."
            ),
            "impact_score": 3,
            "correlated_version": "6.4.0",
            "rating_delta": -0.20,
            "evidence_item_ids": [ev["madduck_rev_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["madduck_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "AI summary is useful but slow on 30-min calls",
                    "excerpt": (
                        "Action items from v6.4.0 are great when they finish, yet longer calls stay stuck on "
                        "transcribing and occasionally mix up speakers."
                    ),
                    "url": "https://apps.apple.com/us/app/id1435773823",
                    "rating": 2,
                    "published_at": _iso(now - timedelta(days=2, hours=2)),
                }
            ],
            "model_used": "openrouter/free",
            "created_at": _iso(now - timedelta(days=1, hours=18)),
        },
        {
            "id": _uid("insight:13:revolut_revpoints"),
            "company_id": _uid("company:revolut"),
            "title": "Revolut v10.58 RevPoints Sadakat Çarpanı ve Metal/Ultra Kademeli Kripto-Yatırım Birleşimi",
            "signal_type": "monetization",
            "feature_summary": (
                "Revolut, v10.58 güncellemesiyle Metal ve Ultra abonelik katmanlarına 2x-10x RevPoints puan "
                "çarpanı eklerken uygulama içinde Hisse ve Kripto sekmelerini tek 'Invest' deneyimi altında "
                "birleştirdi. Günlük kart harcamalarından kazanılan puanlar doğrudan mil ve seyahat indirimine "
                "dönüşüyor."
            ),
            "target_metric": "Monetization",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.77,
                "top_complaints": [
                    "Ücretsiz Standard katmanda RevPoints biriktirmek için yedek para yuvarlama şartının zorlanması",
                ],
                "top_praises": [
                    "Metal/Ultra aboneleri için uçuş mili dönüşümü ve birleşik portföy görünümü yüksek değer algısı yaratıyor",
                    "Tek ekran üzerinden döviz, hisse ve kripto geçiş hızı belirgin şekilde iyileşti",
                ],
            },
            "pm_takeaway": (
                "Revolut, kart kullanım sıklığını ücretli abonelik (Metal/Ultra) yükseltmesine bağlayan güçlü "
                "bir sadakat çarkı kuruyor. TR süper-app ve yatırım ürünlerinde nakit cashback yerine seyahat/yatırım "
                "çarpanlı puan ekonomisi abonelik ARPU'sunu artırmak için test edilmeli."
            ),
            "impact_score": 5,
            "correlated_version": "10.58",
            "rating_delta": 0.03,
            "evidence_item_ids": [ev["revolut_rev_1"], ev["revolut_blog_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["revolut_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Metal plan RevPoints + unified Invest tab feels cohesive",
                    "excerpt": (
                        "Having stocks and crypto inside one Invest view while earning airline miles via RevPoints "
                        "makes the Metal subscription finally pay for itself."
                    ),
                    "url": "https://apps.apple.com/gb/app/id932493382",
                    "rating": 5,
                    "published_at": _iso(now - timedelta(hours=13)),
                },
                {
                    "item_id": ev["revolut_blog_1"],
                    "item_type": "blog_post",
                    "source_name": "Revolut Blog",
                    "title": "Introducing RevPoints multipliers across Metal and Ultra plans",
                    "excerpt": (
                        "Eligible cardholders can now earn accelerated RevPoints on everyday spend and redeem "
                        "points across 30+ airline partners directly inside the app."
                    ),
                    "url": "https://www.revolut.com/blog/",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=1, hours=3)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(hours=9)),
        },
        {
            "id": _uid("insight:14:stripe_adaptive_link"),
            "company_id": _uid("company:stripe"),
            "title": "Stripe Adaptive Acceptance ve Link Tek Tık Ödeme Güncellemesi Checkout Dönüşümünü %2.4 Artırdı",
            "signal_type": "feature_launch",
            "feature_summary": (
                "Stripe ürün duyuruları ve dokümantasyon güncellemelerine göre Adaptive Acceptance makine "
                "öğrenmesi modeli hatalı banka retlerini gerçek zamanlı yeniden denerken, Link tek tık cüzdan "
                "akışı biyometrik doğrulama ile misafir ödeme süresini 6 saniyenin altına indirdi."
            ),
            "target_metric": "Monetization",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.84,
                "top_complaints": [
                    "Link otomatik doldurma penceresinin bazı özel B2B fatura akışlarında geç yüklenmesi",
                ],
                "top_praises": [
                    "Yanlış pozitif kart reddi kurtarma (retry) oranlarındaki artış doğrudan GMV kazancı sağlıyor",
                    "Tek satır Payment Element entegrasyonuyla Link ve yerel yöntemlerin otomatik açılması",
                ],
            },
            "pm_takeaway": (
                "iyzico ve TR PSP ürünleri için küresel benchmark net: ödeme başarısı yalnızca düşük komisyonla "
                "değil, akıllı ret kurtarma ve tek tık kayıtlı kart (Link benzeri PWI) dönüşümüyle kazanılır. "
                "Kendi checkout ürünümüzde 3DS sonrası düşen işlemleri akıllı retry/alternatif yöntem önerisine bağlamalıyız."
            ),
            "impact_score": 5,
            "correlated_version": None,
            "rating_delta": None,
            "evidence_item_ids": [ev["stripe_diff_1"], ev["stripe_blog_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["stripe_diff_1"],
                    "item_type": "page_diff",
                    "source_name": "Jina Page Diff",
                    "title": "Stripe Link & Checkout docs: Passkey one-click autofill benchmark",
                    "excerpt": (
                        "Updated Payment Element conversion metrics show Link one-click checkout lifts "
                        "completed sessions by +2.4% on mobile web and reduces time-to-pay below 6 seconds."
                    ),
                    "url": "https://stripe.com/payments/link",
                    "rating": None,
                    "published_at": _iso(now - timedelta(hours=19)),
                },
                {
                    "item_id": ev["stripe_blog_1"],
                    "item_type": "blog_post",
                    "source_name": "Stripe Blog",
                    "title": "How Adaptive Acceptance recovers false card declines in real time",
                    "excerpt": (
                        "ML-driven ISO message optimization and issuer-specific retry routing recovered "
                        "billions in previously declined legitimate card transactions."
                    ),
                    "url": "https://stripe.com/blog",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=2, hours=1)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(hours=14)),
        },
        {
            "id": _uid("insight:15:supercell_brawl_stars"),
            "company_id": _uid("company:supercell"),
            "title": "Supercell Brawl Stars v59.197 Kupa/Sezon Ekonomisi Yenilemesi ve Mega Kulüp Etkinliği",
            "signal_type": "liveops",
            "feature_summary": (
                "Supercell, Brawl Stars v59.197 güncellemesinde kupa sıfırlama eşiğini 1000+ seviyeye çekerek "
                "yeni Trophy Box sezon ödüllerini ve kulüp arkadaşlarıyla ortak ilerlenen Mega Club LiveOps "
                "etkinliğini başlattı; US App Store sıralaması #11'den #4'e yükseldi."
            ),
            "target_metric": "Engagement",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.85,
                "top_complaints": [
                    "Üst kupa havuzunda eşleştirme süresinin bazı oyun modlarında uzaması",
                ],
                "top_praises": [
                    "1000 kupa altında sezon sonu kaybının kalkması günlük maç motivasyonunu koruyor",
                    "Trophy Box kozmetik ödülleri kulüp içi sosyal rekabeti canlandırdı",
                ],
            },
            "pm_takeaway": (
                "Supercell, oyuncuların sezon sıfırlamasında yaşadığı 'ilerleme kaybı' stresini azaltıp "
                "ödülleri kozmetik Trophy Box + kulüp ortak hedefine taşıyarak oturum sıklığını zirveye çıkardı. "
                "Canlı oyunlarımızda cezalandırıcı sezon reseti yerine kümülatif kulüp sandığı modeli uygulanmalı."
            ),
            "impact_score": 5,
            "correlated_version": "59.197",
            "rating_delta": 0.04,
            "evidence_item_ids": [ev["supercell_rev_1"], ev["supercell_yt_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["supercell_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Trophy rework finally respects casual grind",
                    "excerpt": (
                        "Not losing trophies below 1000 each season and grinding Trophy Boxes with my club "
                        "made Brawl Stars fun to play every day again."
                    ),
                    "url": "https://apps.apple.com/us/app/id1229016807",
                    "rating": 5,
                    "published_at": _iso(now - timedelta(hours=17)),
                },
                {
                    "item_id": ev["supercell_yt_1"],
                    "item_type": "youtube_video",
                    "source_name": "YouTube (Brawl Stars)",
                    "title": "Brawl Talk: Trophy Season Rework & Mega Club Event",
                    "excerpt": (
                        "Detailed breakdown of the 1000-trophy threshold, seasonal Trophy Box tiers, and "
                        "cooperative Mega Club milestone rewards."
                    ),
                    "url": "https://www.youtube.com/@BrawlStars",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=1, hours=7)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(hours=11)),
        },
        {
            "id": _uid("insight:16:habby_capybara_go"),
            "company_id": _uid("company:habby"),
            "title": "Habby Capybara Go! Hibrit-Casual Metin Roguelike + Gacha Ekipman Birleştirme ile Globalde #9'a Yükseldi",
            "signal_type": "market_move",
            "feature_summary": (
                "Asya/Çin-Singapur kaynaklı hibrit-casual dalgasının öncüsü Habby, Capybara Go! v1.4.2 ile "
                "metin-tabanlı roguelike karar döngüsünü Mythic ekipman birleştirme ve S-tier gacha sandık "
                "ekonomisiyle birleştirerek US App Store Top Free'de 14 günde #25'ten #9'a tırmandı."
            ),
            "target_metric": "Monetization",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.78,
                "top_complaints": [
                    "Orta-geç aşama bölümlerde S-tier ekipman birleştirme gereksiniminin enerji darlığı yaratması",
                ],
                "top_praises": [
                    "Tek elle oynanabilen metin-tabanlı roguelike olay akışı kısa molalarda bağımlılık yaratıyor",
                    "Reklamsız çekirdek döngü ve cömert ilk 7 gün elmas ödülleri yüksek D7 retention sağlıyor",
                ],
            },
            "pm_takeaway": (
                "Capybara Go!, düşük üretim maliyetli metin-kart roguelike arayüzünü derin RPG ekipman/gacha "
                "monetizasyonuyla birleştirerek yüksek LTV yakalıyor. TR stüdyoları için puzzle dışında hibrit-casual "
                "roguelike + merge meta kombinasyonu düşük CPI ile yüksek ARPDAU fırsatı sunuyor."
            ),
            "impact_score": 5,
            "correlated_version": "1.4.2",
            "rating_delta": 0.05,
            "evidence_item_ids": [ev["habby_news_1"], ev["habby_rev_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["habby_news_1"],
                    "item_type": "news",
                    "source_name": "Deconstructor of Fun",
                    "title": "How Habby's Capybara Go! scaled text-roguelike hybrid-casual monetization",
                    "excerpt": (
                        "Combining low-friction text choices with deep S-tier gear merging and Guild Expedition "
                        "raids propelled Capybara Go! into top grossing across Asia and US."
                    ),
                    "url": "https://www.deconstructoroffun.com/",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=1, hours=5)),
                },
                {
                    "item_id": ev["habby_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Addictive one-hand text roguelike with deep gear merge",
                    "excerpt": (
                        "Super easy to pick up during commutes, yet Mythic gear upgrades and guild raids give "
                        "you a real reason to keep optimizing builds."
                    ),
                    "url": "https://apps.apple.com/us/app/id6504133583",
                    "rating": 5,
                    "published_at": _iso(now - timedelta(days=2, hours=4)),
                },
            ],
            "model_used": "google/gemini-2.5-flash:free",
            "created_at": _iso(now - timedelta(days=1, hours=6)),
        },
        {
            "id": _uid("insight:17:duolingo_max_lily"),
            "company_id": _uid("company:duolingo"),
            "title": "Duolingo v7.52.0 Max AI Görüntülü Konuşma (Lily) Katmanı ve Seri Dondurma Paywall Optimizasyonu",
            "signal_type": "monetization",
            "feature_summary": (
                "Duolingo, v7.52.0 sürümünde yapay zeka karakteri Lily ile gerçek zamanlı görüntülü konuşma "
                "pratiğini daha fazla dil kursuna açarken, 7+ günlük seri (streak) kırılma anında bağlamsal "
                "Super/Max yükseltme ve Streak Freeze Pro paywall akışını devreye aldı."
            ),
            "target_metric": "Retention",
            "sentiment_breakdown": {
                "dominant_sentiment": "mixed",
                "sentiment_score": 0.68,
                "top_complaints": [
                    "Max aboneliğinin standart Super planına göre fiyat farkının yüksek bulunması",
                ],
                "top_praises": [
                    "Lily ile görüntülü konuşma gerçek konuşma kaygısını azaltıp pratik sıklığını artırıyor",
                    "Seri koruma mekaniği günlük 5 dakikalık alışkanlığı güçlü şekilde sürdürüyor",
                ],
            },
            "pm_takeaway": (
                "Duolingo, AI konuşma pratiğini ayrı bir yüksek fiyatlı 'Max' katmanında konumlandırıp paywall'u "
                "kullanıcının duygusal yatırımının en yüksek olduğu 'seri koruma' anına yerleştiriyor. Dil ve "
                "eğitim uygulamalarımızda AI tutor özelliğini taban pakete gömmek yerine üst katman upsell kancası yapmalıyız."
            ),
            "impact_score": 5,
            "correlated_version": "7.52.0",
            "rating_delta": 0.02,
            "evidence_item_ids": [ev["duolingo_rev_1"], ev["duolingo_blog_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["duolingo_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Video Call with Lily feels natural, Max upgrade is pricey",
                    "excerpt": (
                        "Practicing spoken Spanish with Lily in v7.52.0 is genuinely helpful, though the prompt "
                        "to upgrade to Duolingo Max right after a streak save feels aggressive."
                    ),
                    "url": "https://apps.apple.com/us/app/id570060128",
                    "rating": 4,
                    "published_at": _iso(now - timedelta(days=1, hours=10)),
                },
                {
                    "item_id": ev["duolingo_blog_1"],
                    "item_type": "blog_post",
                    "source_name": "Duolingo Blog",
                    "title": "Scaling Video Call with Lily across Duolingo Max tiers",
                    "excerpt": (
                        "Expanded conversational AI scenarios adapt to learner vocabulary level and drive "
                        "higher weekly speaking minutes among Max subscribers."
                    ),
                    "url": "https://blog.duolingo.com/",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=2, hours=8)),
                },
            ],
            "model_used": "openrouter/free",
            "created_at": _iso(now - timedelta(days=1, hours=15)),
        },
        {
            "id": _uid("insight:18:openai_chatgpt_voice_camera"),
            "company_id": _uid("company:openai"),
            "title": "ChatGPT Mobil v1.2025.042 Gelişmiş Ses ve Canlı Kamera Modu Tüketici AI Çıtasını Yükseltti",
            "signal_type": "feature_launch",
            "feature_summary": (
                "OpenAI, ChatGPT mobil uygulamasının v1.2025.042 güncellemesiyle düşük gecikmeli Advanced Voice "
                "moduna canlı kamera ve ekran paylaşımı desteğini ekledi; uygulama US App Store'da #1 sırasını "
                "pekiştirirken puanını 4.89 seviyesine taşıdı."
            ),
            "target_metric": "Engagement",
            "sentiment_breakdown": {
                "dominant_sentiment": "positive",
                "sentiment_score": 0.89,
                "top_complaints": [
                    "Ücretsiz kullanıcılar için aylık canlı ses/video önizleme dakikasının hızlı tükenmesi",
                ],
                "top_praises": [
                    "Kamerayı cihaza/belgeye tutup anlık sesli rehberlik alma deneyimi metin prompt ihtiyacını azaltıyor",
                    "Kesintiye uğratılabilir (barge-in) doğal ses tonlaması günlük asistan kullanımını artırıyor",
                ],
            },
            "pm_takeaway": (
                "ChatGPT'nin gerçek zamanlı ses + kamera hamlesi, genel amaçlı sohbet arayüzü satan wrapper AI "
                "uygulamaları için rekabet eşiğini sert biçimde yukarı çekti. Bağımsız AI mobil uygulamalar "
                "(Codeway, HubX vb.) dikey iş akışı şablonları, özel çıktı formatları ve çoklu model karşılaştırmasıyla farklılaşmalı."
            ),
            "impact_score": 5,
            "correlated_version": "1.2025.042",
            "rating_delta": 0.03,
            "evidence_item_ids": [ev["openai_rev_1"], ev["openai_news_1"]],
            "evidence_snippets": [
                {
                    "item_id": ev["openai_rev_1"],
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "Live camera in Voice Mode changes how I troubleshoot",
                    "excerpt": (
                        "Pointing my phone camera at router cables and getting instant step-by-step voice "
                        "feedback in v1.2025.042 makes typing prompts feel outdated."
                    ),
                    "url": "https://apps.apple.com/us/app/id6448311069",
                    "rating": 5,
                    "published_at": _iso(now - timedelta(hours=15)),
                },
                {
                    "item_id": ev["openai_news_1"],
                    "item_type": "news",
                    "source_name": "TechCrunch",
                    "title": "ChatGPT mobile rolls out live video and screen sharing in Advanced Voice",
                    "excerpt": (
                        "OpenAI brings multimodal live camera and screen understanding to ChatGPT mobile, "
                        "pushing real-time voice sessions to record consumer engagement."
                    ),
                    "url": "https://techcrunch.com/",
                    "rating": None,
                    "published_at": _iso(now - timedelta(days=2, hours=12)),
                },
            ],
            "model_used": "openrouter/free",
            "created_at": _iso(now - timedelta(hours=20)),
        },
    ]


def _build_weekly_digests(now: datetime, insights: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build 3 realistic weekly digest entries ('gaming', 'fintech', and 'mobile_apps')."""
    today = now.date()
    week_end = today - timedelta(days=1)
    week_start = week_end - timedelta(days=6)
    prev_week_end = week_start - timedelta(days=1)
    prev_week_start = prev_week_end - timedelta(days=6)

    gaming_ids = [
        item["id"]
        for item in insights
        if item["company_id"]
        in {
            _uid("company:dream-games"),
            _uid("company:peak"),
            _uid("company:supercell"),
            _uid("company:habby"),
        }
    ]
    fintech_ids = [
        item["id"]
        for item in insights
        if item["company_id"]
        in {
            _uid("company:midas"),
            _uid("company:papara"),
            _uid("company:iyzico"),
            _uid("company:revolut"),
            _uid("company:stripe"),
            None,
        }
    ]
    mobile_app_ids = [
        item["id"]
        for item in insights
        if item["company_id"]
        in {
            _uid("company:codeway"),
            _uid("company:hubx"),
            _uid("company:mad-duck"),
            _uid("company:duolingo"),
            _uid("company:openai"),
        }
    ]

    return [
        {
            "id": _uid("digest:gaming:current"),
            "week_start": week_start.isoformat(),
            "week_end": week_end.isoformat(),
            "sector": "gaming",
            "title": f"TR & Global Mobil Oyun PM Radarı ({week_start.strftime('%d.%m')} - {week_end.strftime('%d.%m')})",
            "summary_markdown": (
                "### TR & Global Mobil Oyun Dikeyinde Haftanın Özeti\n\n"
                "- **TR — Dream Games & Peak:** Royal Match *Winter Crown League* takım etkinliği ile US App Store "
                "Top Free listesinde #9'a, Royal Kingdom ise *Kingdom Pass* ile #8'e yükseldi. Peak (Toon Blast) "
                "v17415 sonrası Magic Hat seri kaybı pop-up'larıyla `1–3★` şikayet artışı yaşadı (`-0.06`).\n"
                "- **Global — Supercell & Habby:** Brawl Stars v59.197 kupa/sezon ekonomisi yenilemesi ve Mega Kulüp "
                "etkinliğiyle #4'e çıkarken (`+0.04`), Asya/SG merkezli Habby'nin *Capybara Go!* oyunu metin-roguelike + "
                "gacha ekipman birleştirme modeliyle #9'a tırmandı (`+0.05`)."
            ),
            "highlights": [
                {
                    "company_slug": "dream-games",
                    "company_name": "Dream Games",
                    "headline": "Royal Match (#9) ve Royal Kingdom (#8) US Top 10'da çift haneli ivme",
                    "impact_score": 4,
                    "signal_type": "liveops",
                    "takeaway": "Mikro-takım sandık görevleri ve boss kreatifleri ile sosyal retention'ı artırın.",
                },
                {
                    "company_slug": "supercell",
                    "company_name": "Supercell",
                    "headline": "Brawl Stars v59.197 kupa sıfırlama reformu + Mega Kulüp ile US #4",
                    "impact_score": 5,
                    "signal_type": "liveops",
                    "takeaway": "Cezalandırıcı sezon reseti yerine kümülatif kulüp sandığı ödülleri kurgulayın.",
                },
                {
                    "company_slug": "habby",
                    "company_name": "Habby",
                    "headline": "Capybara Go! hibrit-casual metin roguelike + gacha modeliyle US #9",
                    "impact_score": 5,
                    "signal_type": "market_move",
                    "takeaway": "Düşük CPI'lı metin-roguelike akışını derin ekipman merge/gacha ekonomisiyle birleştirin.",
                },
            ],
            "insight_ids": gaming_ids,
            "webhook_sent_at": _iso(now - timedelta(hours=1)),
            "created_at": _iso(now - timedelta(hours=1)),
        },
        {
            "id": _uid("digest:fintech:current"),
            "week_start": prev_week_start.isoformat(),
            "week_end": prev_week_end.isoformat(),
            "sector": "fintech",
            "title": f"TR & Global Fintech Radarı ({prev_week_start.strftime('%d.%m')} - {prev_week_end.strftime('%d.%m')})",
            "summary_markdown": (
                "### TR & Global Fintech Dikeyinde Haftanın Özeti\n\n"
                "- **TR — Midas, Papara, iyzico & BDDK/TCMB:** Midas v3.14.0 otomatik temettü radarı seans açılışı "
                "gecikmesiyle `-0.25`, Papara v5.8.2 zorunlu NFC/KYC akışıyla `-0.30` puan kaybı yaşadı. iyzico "
                "komisyon güncellemesi + mutabakat webhook'u ve BDDK/TCMB FAST/KYC duyuruları öne çıktı.\n"
                "- **Global — Revolut & Stripe:** Revolut v10.58 RevPoints çarpanı ile Metal/Ultra abonelik + "
                "birleşik Invest sekmesini güçlendirdi; Stripe Adaptive Acceptance + Link tek tık ödeme akışı "
                "checkout dönüşümünde `%2.4` artış benchmark'ı sundu."
            ),
            "highlights": [
                {
                    "company_slug": "midas",
                    "company_name": "Midas",
                    "headline": "v3.14.0 Temettü Radarı yayında; seans açılışı performans düşüşü (-0.25)",
                    "impact_score": 5,
                    "signal_type": "feature_launch",
                    "takeaway": "Analitik modülleri yoğun emir akışından asenkron izole edin.",
                },
                {
                    "company_slug": "revolut",
                    "company_name": "Revolut",
                    "headline": "v10.58 RevPoints çarpanı ve Metal/Ultra yatırım-kripto birleşimi",
                    "impact_score": 5,
                    "signal_type": "monetization",
                    "takeaway": "Kart sadakat puanlarını abonelik kademesi ve yatırım ürünleriyle bağlayın.",
                },
                {
                    "company_slug": "stripe",
                    "company_name": "Stripe",
                    "headline": "Adaptive Acceptance + Link tek tık ödeme ile +%2.4 checkout dönüşümü",
                    "impact_score": 5,
                    "signal_type": "feature_launch",
                    "takeaway": "3DS/ret sonrası akıllı retry ve tek tık kayıtlı kart deneyimini önceliklendirin.",
                },
                {
                    "company_slug": None,
                    "company_name": "BDDK / TCMB Radarı",
                    "headline": "Uzaktan KYC denetim sıkılaştırması ve FAST limit artış takvimi",
                    "impact_score": 5,
                    "signal_type": "regulatory",
                    "takeaway": "NFC hatasında otomatik görüntülü/OCR fallback ve yüksek limit cüzdan kampanyası planlayın.",
                },
            ],
            "insight_ids": fintech_ids,
            "webhook_sent_at": _iso(now - timedelta(days=7)),
            "created_at": _iso(now - timedelta(days=7)),
        },
        {
            "id": _uid("digest:mobile_apps:current"),
            "week_start": week_start.isoformat(),
            "week_end": week_end.isoformat(),
            "sector": "mobile_apps",
            "title": f"TR & Global Mobil Uygulama PM Radarı ({week_start.strftime('%d.%m')} - {week_end.strftime('%d.%m')})",
            "summary_markdown": (
                "### TR & Global Mobil Uygulama Dikeyinde Haftanın Özeti\n\n"
                "- **TR — Codeway, HubX & Mad Duck:** Codeway Chat AI v4.12.0 Deep Research ajanı + haftalık Pro "
                "paywall'unu (`-0.06`), HubX DaVinci v3.9.0 AI Video Motion ile US #19 yükselişini (`+0.04`), "
                "Mad Duck Rink v6.4.0 ise AI çağrı özetini (`-0.20`) yayınladı.\n"
                "- **Global — Duolingo & OpenAI:** Duolingo v7.52.0 Max AI görüntülü konuşma (Lily) ve seri "
                "koruma paywall'unu genişletirken, OpenAI ChatGPT Mobil v1.2025.042 gelişmiş ses ve canlı kamera "
                "moduyla US #1 konumunu pekiştirdi (`4.89★`)."
            ),
            "highlights": [
                {
                    "company_slug": "codeway",
                    "company_name": "Codeway",
                    "headline": "Chat AI v4.12.0 Deep Research ajanı ve haftalık Pro paywall optimizasyonu",
                    "impact_score": 4,
                    "signal_type": "monetization",
                    "takeaway": "İlk PDF/belge değerini ücretsiz verip paywall'u ikinci derin sorguda gösterin.",
                },
                {
                    "company_slug": "duolingo",
                    "company_name": "Duolingo",
                    "headline": "Duolingo Max AI görüntülü konuşma (Lily) ve streak koruma upsell'i",
                    "impact_score": 5,
                    "signal_type": "monetization",
                    "takeaway": "AI tutor deneyimini taban plan yerine duygusal yatırım anında üst katmana bağlayın.",
                },
                {
                    "company_slug": "openai",
                    "company_name": "OpenAI",
                    "headline": "ChatGPT Mobil gelişmiş ses + canlı kamera modu ile 4.89★ ve US #1",
                    "impact_score": 5,
                    "signal_type": "feature_launch",
                    "takeaway": "Bağımsız AI uygulamalarında dikey iş akışı şablonları ve çoklu modelle farklılaşın.",
                },
            ],
            "insight_ids": mobile_app_ids,
            "webhook_sent_at": _iso(now - timedelta(hours=2)),
            "created_at": _iso(now - timedelta(hours=2)),
        },
    ]


def _build_pipeline_runs(now: datetime) -> list[dict[str, Any]]:
    """Build 3 realistic pipeline execution telemetry logs."""
    return [
        {
            "id": _uid("run:1:latest"),
            "run_type": "scrape_and_analyze",
            "status": "success",
            "started_at": _iso(now - timedelta(hours=3, minutes=2)),
            "finished_at": _iso(now - timedelta(hours=3)),
            "items_fetched": 74,
            "items_inserted": 21,
            "insights_created": 5,
            "llm_requests_used": 5,
            "source_stats": {
                "google_news": 26,
                "app_store": 20,
                "play_store": 16,
                "jina_diff": 7,
                "youtube": 4,
            },
            "errors": [],
        },
        {
            "id": _uid("run:2:digest"),
            "run_type": "weekly_digest",
            "status": "success",
            "started_at": _iso(now - timedelta(hours=1, minutes=1)),
            "finished_at": _iso(now - timedelta(hours=1)),
            "items_fetched": 0,
            "items_inserted": 0,
            "insights_created": 0,
            "llm_requests_used": 1,
            "source_stats": {"insights_summarized": 6, "webhooks_dispatched": 1},
            "errors": [],
        },
        {
            "id": _uid("run:3:partial"),
            "run_type": "scrape_and_analyze",
            "status": "partial",
            "started_at": _iso(now - timedelta(hours=15, minutes=4)),
            "finished_at": _iso(now - timedelta(hours=15)),
            "items_fetched": 58,
            "items_inserted": 14,
            "insights_created": 4,
            "llm_requests_used": 4,
            "source_stats": {
                "google_news": 22,
                "app_store": 18,
                "play_store": 12,
                "jina_diff": 6,
            },
            "errors": [
                "youtube:dream-games:Royal Match: HTTP 429; sonraki çalışmada yeniden denenecek"
            ],
        },
    ]


def get_mock_dataset() -> dict[str, Any]:
    """Generate a fresh, consistent mock dataset anchored to the current UTC timestamp."""
    now = datetime.now(UTC)
    companies = _build_companies()
    store_snapshots = _build_store_snapshots(now)
    insights = _build_insights(now)
    weekly_digests = _build_weekly_digests(now, insights)
    pipeline_runs = _build_pipeline_runs(now)
    return {
        "companies": companies,
        "store_snapshots": store_snapshots,
        "insights": insights,
        "weekly_digests": weekly_digests,
        "pipeline_runs": pipeline_runs,
    }
