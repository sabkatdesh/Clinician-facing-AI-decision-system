import importlib.util
import sys
from pathlib import Path

DOCTOR_PATH = Path(__file__).resolve().parents[2] / "scripts" / "doctor.py"
SECRET = "synthetic-secret-value-123456"


def _load_doctor():
    spec = importlib.util.spec_from_file_location("doctor_under_test", DOCTOR_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses need the module registered
    spec.loader.exec_module(module)
    return module


doctor = _load_doctor()

FULL_ENV = {
    "SUPABASE_URL": "https://abc.supabase.example.test",
    "SUPABASE_SERVICE_KEY": SECRET,
    "SUPABASE_DB_URL": f"postgresql://postgres.synthproj12345:{SECRET}@db.example.test:5432/postgres",
    "UPSTASH_REDIS_URL": f"rediss://default:{SECRET}@redis.example.test:6379",
    "AWS_REGION": "us-east-1",
    "COHERE_API_KEY": SECRET,
}


class FakeResponse:
    def __init__(self, status_code=200, text="ok"):
        self.status_code = status_code
        self.text = text


class FakeHTTP:
    def __init__(self, responses=None, raises=None):
        self.responses = responses or {}
        self.raises = raises or {}
        self.calls = []

    def _answer(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        for fragment, exc in self.raises.items():
            if fragment in url:
                raise exc
        for fragment, response in self.responses.items():
            if fragment in url:
                return response
        return FakeResponse()

    def get(self, url, **kwargs):
        return self._answer("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self._answer("POST", url, **kwargs)


class FakePgConnection:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, query):
        return self

    def fetchone(self):
        return (1,)


class FakeRedis:
    def __init__(self, ok=True):
        self.ok = ok

    def ping(self):
        if not self.ok:
            raise ConnectionError(f"cannot reach redis with {SECRET}")
        return True


def _ctx(env=None, http=None, pg=None, redis=None, bedrock=None, embed=None):
    return doctor.Context(
        env=FULL_ENV if env is None else env,
        http=http or FakeHTTP(),
        pg_connect=pg or (lambda url: FakePgConnection()),
        redis_from_url=redis or (lambda url: FakeRedis()),
        bedrock_converse=bedrock or (lambda region, profile, model_id: "ok"),
        bedrock_embed=embed or (lambda region, profile, model_id: 1024),
    )


def _by_name(results):
    return {r.name: r for r in results}


def test_all_services_pass_when_everything_answers():
    results = doctor.run_checks(_ctx())
    assert [r.status for r in results] == ["PASS"] * len(results)
    assert set(_by_name(results)) == {
        "supabase_rest",
        "supabase_postgres",
        "upstash_redis",
        "bedrock_llm",
        "titan_embeddings",
        "knowledge_db",
        "cohere",
    }


def test_missing_env_is_reported_by_variable_name_only():
    env = {k: v for k, v in FULL_ENV.items() if k != "COHERE_API_KEY"}
    result = _by_name(doctor.run_checks(_ctx(env=env)))["cohere"]
    assert result.status == "FAIL"
    assert result.detail == "missing: COHERE_API_KEY"


def test_http_failure_shows_status_and_host_not_the_url_or_key():
    http = FakeHTTP(responses={"api.cohere.com": FakeResponse(401, f"Access denied for key {SECRET}")})
    result = _by_name(doctor.run_checks(_ctx(http=http)))["cohere"]
    assert result.status == "FAIL"
    assert "401" in result.detail and "api.cohere.com" in result.detail
    assert SECRET not in result.detail


def test_titan_check_fails_on_the_wrong_dimension():
    ctx = _ctx(embed=lambda region, profile, model_id: 512)
    result = doctor.run_checks(ctx, only=["titan_embeddings"])[0]
    assert result.status == "FAIL" and "512" in result.detail


def test_knowledge_db_check_prefers_its_own_url():
    seen = []

    def pg(url):
        seen.append(url)
        return FakePgConnection()

    env = FULL_ENV | {"KNOWLEDGE_DB_URL": "postgresql://kb.example.test:5432/postgres"}
    result = doctor.run_checks(_ctx(env=env, pg=pg), only=["knowledge_db"])[0]
    assert result.status == "PASS" and "kb.example.test" in result.detail
    assert seen == [env["KNOWLEDGE_DB_URL"]]


def test_exceptions_become_fail_without_leaking_secrets():
    http = FakeHTTP(raises={"supabase.example.test": TimeoutError(f"timed out for {SECRET}")})
    result = _by_name(doctor.run_checks(_ctx(http=http)))["supabase_rest"]
    assert result.status == "FAIL"
    assert "TimeoutError" in result.detail
    assert SECRET not in result.detail


def test_redis_and_postgres_failures_do_not_leak_secrets():
    def bad_pg(url):
        raise OSError(f"connection to {url} refused")

    results = _by_name(doctor.run_checks(_ctx(pg=bad_pg, redis=lambda url: FakeRedis(ok=False))))
    for name in ("supabase_postgres", "upstash_redis"):
        assert results[name].status == "FAIL"
        assert SECRET not in results[name].detail


def test_only_filter_picks_the_named_checks():
    results = doctor.run_checks(_ctx(), only=["titan_embeddings", "knowledge_db"])
    assert [r.name for r in results] == ["titan_embeddings", "knowledge_db"]


def test_main_exit_code_and_output(capsys):
    ok = doctor.main(["--only", "cohere"], ctx=_ctx())
    out = capsys.readouterr().out
    assert ok == 0
    assert "PASS" in out and "cohere" in out

    env = {k: v for k, v in FULL_ENV.items() if k != "COHERE_API_KEY"}
    bad = doctor.main(["--only", "cohere"], ctx=_ctx(env=env))
    out = capsys.readouterr().out
    assert bad == 1
    assert "FAIL" in out
    assert SECRET not in out


def test_main_prints_a_summary_line(capsys):
    doctor.main([], ctx=_ctx())
    assert "7/7 passed" in capsys.readouterr().out


def test_importing_the_script_has_no_side_effects():
    assert callable(doctor.main)
    assert not hasattr(doctor, "load_dotenv_called")


def test_database_user_from_the_url_is_not_printed():
    """libpq echoes the user (`postgres.<project ref>`) in its error text; the doctor must not print it."""

    def bad_pg(url):
        raise OSError("FATAL: tenant/user postgres.synthproj12345 not found")

    result = _by_name(doctor.run_checks(_ctx(pg=bad_pg)))["supabase_postgres"]
    assert result.status == "FAIL"
    assert "synthproj12345" not in result.detail


def test_bedrock_check_names_model_and_region_and_hides_secrets():
    seen = []
    ok = doctor.run_checks(_ctx(bedrock=lambda *args: seen.append(args)), only=["bedrock_llm"])[0]
    assert ok.status == "PASS" and "us-east-1" in ok.detail
    assert seen == [("us-east-1", None, "us.anthropic.claude-sonnet-4-6")]

    def boom(*args):
        raise RuntimeError(f"AccessDeniedException {SECRET}")

    bad = doctor.run_checks(_ctx(bedrock=boom), only=["bedrock_llm"])[0]
    assert bad.status == "FAIL" and SECRET not in bad.detail
