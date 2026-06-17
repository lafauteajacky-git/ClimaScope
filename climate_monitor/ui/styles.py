from __future__ import annotations

CUSTOM_CSS = """
<style>
    :root {
        --auria-terracotta-light: #E29A79;
        --auria-terracotta: #DC8056;
        --auria-navy: #2C3446;
        --auria-blue: #39506C;
        --auria-mist: #AEC2D8;
        --auria-soft: #E7E6E6;
        --auria-bg: #FCFBFA;
    }
    .main {
        background: linear-gradient(180deg, rgba(252,251,250,1) 0%, rgba(247,244,241,1) 100%);
    }
    h1, h2, h3, h4 {
        color: var(--auria-navy);
        letter-spacing: -0.02em;
    }
    .auria-card {
        background: white;
        border: 1px solid rgba(44, 52, 70, 0.08);
        border-radius: 18px;
        padding: 1.1rem 1.2rem;
        box-shadow: 0 10px 30px rgba(44, 52, 70, 0.06);
        margin-bottom: 1rem;
    }
    .auria-kpi {
        padding: 1rem;
        border-radius: 16px;
        background: linear-gradient(180deg, rgba(255,255,255,1) 0%, rgba(243,239,236,0.55) 100%);
        border: 1px solid rgba(220, 128, 86, 0.18);
        min-height: 145px;
    }
    .auria-kpi-title {
        color: var(--auria-blue);
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .auria-kpi-score {
        color: var(--auria-navy);
        font-size: 2rem;
        font-weight: 700;
        margin: 0.2rem 0;
    }
    .auria-pill {
        display: inline-block;
        background: rgba(220, 128, 86, 0.12);
        color: var(--auria-terracotta);
        border-radius: 999px;
        padding: 0.2rem 0.65rem;
        font-size: 0.8rem;
        margin-right: 0.4rem;
        margin-bottom: 0.3rem;
    }
    .auria-banner {
        background: linear-gradient(
            110deg,
            rgba(44,52,70,1) 0%,
            rgba(57,80,108,1) 55%,
            rgba(220,128,86,0.92) 100%
        );
        color: white;
        border-radius: 22px;
        padding: 1.5rem;
        margin-bottom: 1.25rem;
    }
    .auria-warning {
        border-left: 4px solid var(--auria-terracotta);
        background: rgba(226,154,121,0.10);
        border-radius: 12px;
        padding: 1rem;
        color: var(--auria-navy);
    }
</style>
"""
