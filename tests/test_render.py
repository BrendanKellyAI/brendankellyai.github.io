from datetime import date

from hub.context import install_course_globals
from hub.loaders import DATA_DIR
from hub.models import Episode, Season
from hub.render import (
    adjacent,
    asset_url,
    episode_url_slug,
    format_date,
    format_label,
    has_value,
    load_site_data,
    make_environment,
    png_size,
    season_url_slug,
)
from hub.structured_data import creative_work_jsonld

SEASON_S1 = Season.model_validate(
    {
        "code": "S1",
        "number": 1,
        "slug": "how-llms-work",
        "title": "How LLMs work",
        "type": "technical",
        "description": "What a large language model does.",
    }
)


def test_episode_url_slug():
    episode = Episode.model_validate(
        {
            "code": "S1 E2",
            "season": "S1",
            "number": 2,
            "slug": "tokens",
            "title": "Tokens",
            "format": "explainer",
        }
    )
    assert episode_url_slug(episode) == "s1-e2-tokens"


def test_season_url_slug():
    assert season_url_slug(SEASON_S1) == "s1-how-llms-work"


def test_format_label():
    assert format_label("field_note") == "Field note"


def test_format_date_strips_leading_zero():
    assert format_date(date(2026, 10, 6)) == "6 October 2026"


def test_has_value_rejects_placeholder_and_blank():
    assert has_value("TO_BE_SUPPLIED") is False
    assert has_value("") is False
    assert has_value(None) is False


def test_has_value_accepts_real_content():
    assert has_value("A real newsletter URL") is True


def test_png_size_reads_dimensions(tmp_path):
    header = (
        b"\x89PNG\r\n\x1a\n"
        + (13).to_bytes(4, "big")
        + b"IHDR"
        + (1080).to_bytes(4, "big")
        + (1350).to_bytes(4, "big")
    )
    path = tmp_path / "cover.png"
    path.write_bytes(header)
    assert png_size(path) == (1080, 1350)


def test_png_size_returns_none_for_non_png(tmp_path):
    path = tmp_path / "cover.jpg"
    path.write_bytes(b"\xff\xd8\xff not a png at all, just some bytes")
    assert png_size(path) is None


def test_adjacent_finds_neighbours():
    items = ["a", "b", "c"]
    assert adjacent(items, "a") == (None, "b")
    assert adjacent(items, "b") == ("a", "c")
    assert adjacent(items, "c") == ("b", None)


def test_load_site_data_groups_episodes_by_season():
    data = load_site_data(DATA_DIR)
    assert len(data.seasons) == 15
    assert len(data.episodes_for("S1")) == 13
    assert [ep.number for ep in data.episodes_for("S2")] == list(range(17))
    assert [ep.number for ep in data.episodes_for("S3")] == list(range(13))
    assert [ep.number for ep in data.episodes_for("S4")] == list(range(15))
    assert [ep.number for ep in data.episodes_for("S5")] == list(range(17))
    assert data.episodes_for("S6") == []
    published = data.published_episodes
    assert all(ep.status.value == "published" for ep in published)
    if published:
        assert data.latest_episode.publish_date == max(ep.publish_date for ep in published)
    else:
        assert data.latest_episode is None


def test_environment_renders_episode_page_for_a_published_episode():
    season = SEASON_S1
    episode = Episode.model_validate(
        {
            "code": "S1 E2",
            "season": "S1",
            "number": 2,
            "slug": "tokens",
            "title": "Tokens",
            "format": "explainer",
            "status": "published",
            "publish_date": "2026-10-06",
            "summary": "Tokens are the unit behind every cost and latency figure.",
            "decision_rule": "Measure cost, latency, and limits in tokens.",
            "linkedin_url": "https://www.linkedin.com/posts/example",
            "deck_pdf": "bk-s1-e2-tokens-v1.pdf",
            "cover_image": "cover.png",
            "og_image": "og.png",
            "lab_path": "episodes/s1-e2-tokens",
        }
    )
    site = load_site_data(DATA_DIR).site
    env = make_environment()
    install_course_globals(env, load_site_data(DATA_DIR))
    template = env.get_template("episode.html")
    html = template.render(
        site=site,
        season=season,
        episode=episode,
        previous_episode=None,
        next_episode=None,
        active_nav="seasons",
        social_image_path="/static/episodes/s1-e2-tokens/og.png",
        work_jsonld=creative_work_jsonld(site, episode, season),
    )
    assert "Tokens" in html
    assert "Decision rule" in html
    assert "Measure cost, latency, and limits in tokens." in html
    assert "/static/episodes/s1-e2-tokens/bk-s1-e2-tokens-v1.pdf" in html
    # No slides were rendered for this episode, so the page falls back to the PDF.
    assert "The slides for this lesson are available as a" in html
    assert "episodes/s1-e2-tokens" in html

    new_tab = 'target="_blank" rel="noopener noreferrer"'
    assert f'href="/static/episodes/s1-e2-tokens/bk-s1-e2-tokens-v1.pdf" {new_tab}' in html
    assert "(opens the PDF deck in a new tab)" in html
    assert html.count('target="_blank"') == 1
    # Content pages never link to the LinkedIn post; LinkedIn is for announcements only.
    assert "https://www.linkedin.com/posts/example" not in html


def test_environment_renders_playbook_slides():
    episode = Episode.model_validate(
        {
            "code": "S1 E3",
            "season": "S1",
            "number": 3,
            "slug": "playbook-example",
            "title": "A playbook",
            "format": "playbook",
            "status": "published",
            "publish_date": "2026-10-06",
            "summary": "A one sentence summary of the playbook.",
            "decision_rule": "Follow the steps in order.",
            "linkedin_url": "https://www.linkedin.com/posts/example",
            "deck_pdf": "bk-s1-e3-playbook-example-v1.pdf",
            "cover_image": "cover.png",
            "og_image": "og.png",
            "playbook_slides": [{"file": "slide1.png", "alt": "Step one of the playbook."}],
        }
    )
    site = load_site_data(DATA_DIR).site
    env = make_environment()
    install_course_globals(env, load_site_data(DATA_DIR))
    template = env.get_template("episode.html")
    html = template.render(
        site=site,
        season=SEASON_S1,
        episode=episode,
        previous_episode=None,
        next_episode=None,
        active_nav="seasons",
        social_image_path="/static/episodes/s1-e3-playbook-example/og.png",
        work_jsonld=creative_work_jsonld(site, episode, SEASON_S1),
    )
    assert "Step one of the playbook." in html
    assert "slide1.png" in html


def test_environment_renders_field_note_links():
    episode = Episode.model_validate(
        {
            "code": "S1 E7",
            "season": "S1",
            "number": 7,
            "slug": "lost-in-the-middle",
            "title": "Field note: lost in the middle",
            "format": "field_note",
            "status": "published",
            "publish_date": "2026-11-01",
            "summary": "A one sentence field note summary.",
            "decision_rule": "Trust the middle of long context less than the ends.",
            "linkedin_url": "https://www.linkedin.com/posts/example",
            "deck_pdf": "bk-s1-e7-lost-in-the-middle-v1.pdf",
            "cover_image": "cover.png",
            "og_image": "og.png",
            "article_url": "https://www.linkedin.com/pulse/example",
            "lab_path": "field-notes/s1-e7-lost-in-the-middle",
        }
    )
    site = load_site_data(DATA_DIR).site
    env = make_environment()
    install_course_globals(env, load_site_data(DATA_DIR))
    template = env.get_template("episode.html")
    html = template.render(
        site=site,
        season=SEASON_S1,
        episode=episode,
        previous_episode=None,
        next_episode=None,
        active_nav="seasons",
        social_image_path="/static/episodes/s1-e7-lost-in-the-middle/og.png",
        work_jsonld=creative_work_jsonld(site, episode, SEASON_S1),
    )
    assert "Read the article" in html
    assert "https://www.linkedin.com/pulse/example" in html
    assert "Run the experiment" in html
    assert "field-notes/s1-e7-lost-in-the-middle" in html


def test_environment_renders_s0_episode_without_season():
    episode = Episode.model_validate(
        {
            "code": "S0",
            "season": None,
            "number": 0,
            "slug": "series-intro",
            "title": "Applied AI: the series",
            "format": "series_intro",
            "status": "published",
            "publish_date": "2026-09-20",
            "summary": "The introduction to the applied AI series.",
            "linkedin_url": "https://www.linkedin.com/posts/example",
            "deck_pdf": "bk-s0-series-intro-v1.pdf",
            "cover_image": "cover.png",
            "og_image": "og.png",
        }
    )
    site = load_site_data(DATA_DIR).site
    env = make_environment()
    install_course_globals(env, load_site_data(DATA_DIR))
    template = env.get_template("episode.html")
    html = template.render(
        site=site,
        season=None,
        episode=episode,
        previous_episode=None,
        next_episode=None,
        active_nav="seasons",
        social_image_path="/static/episodes/s0-series-intro/og.png",
        work_jsonld=creative_work_jsonld(site, episode, None),
    )
    assert "Applied AI: the series" in html
    assert "Decision rule" not in html


def test_asset_url_adds_a_content_hash(tmp_path):
    (tmp_path / "css").mkdir()
    (tmp_path / "css" / "style.css").write_text("body {}", encoding="utf-8")

    first = asset_url("/static/css/style.css", tmp_path)
    (tmp_path / "css" / "style.css").write_text("body { color: red; }", encoding="utf-8")
    second = asset_url("/static/css/style.css", tmp_path)

    assert first.startswith("/static/css/style.css?v=")
    assert first != second, "a changed file gets a new URL"


def test_asset_url_leaves_unknown_paths_alone(tmp_path):
    assert asset_url("/static/js/missing.js", tmp_path) == "/static/js/missing.js"
    assert asset_url("https://example.com/x.js", tmp_path) == "https://example.com/x.js"


def _render_about(site):
    env = make_environment()
    install_course_globals(env, load_site_data(DATA_DIR))
    return env.get_template("about.html").render(
        site=site, active_nav="about", social_image_path="/x.png", person_jsonld={}
    )


def test_analytics_tag_on_every_page_with_consent_defaults_first():
    site = load_site_data(DATA_DIR).site.model_copy(update={"analytics_id": "G-ABC1234"})
    html = _render_about(site)
    # Consent Mode: the defaults script runs before the GA tag, and the banner sets cookies.
    defaults = html.index("/static/js/analytics.js")
    tag = html.index("https://www.googletagmanager.com/gtag/js?id=G-ABC1234")
    assert defaults < tag
    assert 'data-ga-id="G-ABC1234"' in html
    assert "/static/js/consent.js" in html
    assert "data-consent" in html
    assert "Cookie settings" in html
    assert 'id="privacy"' in html


def test_no_analytics_markup_without_an_analytics_id():
    site = load_site_data(DATA_DIR).site.model_copy(update={"analytics_id": ""})
    html = _render_about(site)
    assert "data-consent" not in html
    assert "consent.js" not in html
    assert "analytics.js" not in html
    assert "googletagmanager" not in html
    assert 'href="/privacy/"' in html


def _render_privacy(site):
    env = make_environment()
    install_course_globals(env, load_site_data(DATA_DIR))
    return env.get_template("privacy.html").render(site=site, social_image_path="/x.png")


def test_privacy_page_covers_analytics_when_enabled():
    site = load_site_data(DATA_DIR).site.model_copy(
        update={"analytics_id": "G-ABC1234"}
    )
    html = _render_privacy(site)
    # Privacy requests go to LinkedIn; no email address is published.
    assert "send me a message on LinkedIn" in html
    assert site.linkedin_profile_url in html
    assert "mailto:" not in html
    assert "_ga_ABC1234" in html
    assert "Data Protection Commission" in html
    assert "Article 6(1)(a)" in html
    assert "Analytics without cookies" in html
    assert "counts the visit without cookies" in html


def test_privacy_page_without_analytics_says_no_cookies():
    site = load_site_data(DATA_DIR).site.model_copy(
        update={"analytics_id": ""}
    )
    html = _render_privacy(site)
    assert "The site uses no analytics and sets no cookies." in html
    assert "_ga" not in html


def test_season_pdf_link_shows_only_when_published():
    env = make_environment()
    data = load_site_data(DATA_DIR)
    install_course_globals(env, data)
    template = env.get_template("season.html")
    with_pdf = SEASON_S1.model_copy(
        update={"pdf_url": "https://example.com/s1.pdf", "pdf_pages": 190, "pdf_size_mb": 36.1}
    )

    def render(season):
        return template.render(
            site=data.site, season=season, episodes=data.episodes_for("S1"),
            previous_season=None, next_season=None, social_image_path="/x.png",
        )

    html = render(with_pdf)
    assert 'href="https://example.com/s1.pdf"' in html
    assert "Read the whole season" in html
    assert "190 slides" in html
    assert "Read the whole season" not in render(SEASON_S1)
