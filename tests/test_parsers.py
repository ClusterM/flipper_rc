import pytest
import importlib.util
from pathlib import Path


_PARSERS_PATH = Path(__file__).resolve().parents[1] / "custom_components" / "flipper_rc" / "parsers.py"
_SPEC = importlib.util.spec_from_file_location("flipper_rc_parsers", _PARSERS_PATH)
_MODULE = importlib.util.module_from_spec(_SPEC)
assert _SPEC is not None and _SPEC.loader is not None
_SPEC.loader.exec_module(_MODULE)

parse_key_value_payload = _MODULE.parse_key_value_payload
parse_subghz_command = _MODULE.parse_subghz_command
parse_subghz_file_command = _MODULE.parse_subghz_file_command


def test_parse_key_value_payload_splits_once():
    payload = "path=/ext/subghz/foo=bar.sub,repeat=2"
    data = parse_key_value_payload(payload, "invalid")
    assert data["path"] == "/ext/subghz/foo=bar.sub"
    assert data["repeat"] == "2"


def test_parse_subghz_command_key_value_success():
    parsed = parse_subghz_command("subghz:key=0x123456,freq=433920000,te=350,repeat=3,antenna=1")
    assert parsed == {
        "key": 0x123456,
        "frequency": 433920000,
        "te": 350,
        "repeat": 3,
        "antenna": 1,
    }


def test_parse_subghz_command_positional_success():
    parsed = parse_subghz_command("subghz:0x123456,433920000,350,1,0")
    assert parsed == {
        "key": 0x123456,
        "frequency": 433920000,
        "te": 350,
        "repeat": 1,
        "antenna": 0,
    }


def test_parse_subghz_command_rejects_bad_antenna():
    with pytest.raises(ValueError, match="antenna"):
        parse_subghz_command("subghz:key=0x123456,freq=433920000,antenna=2")


def test_parse_subghz_command_rejects_non_positive_frequency():
    with pytest.raises(ValueError, match="frequency"):
        parse_subghz_command("subghz:key=0x123456,freq=0")


def test_parse_subghz_command_key_value_includes_original_reason():
    with pytest.raises(ValueError, match="missing '='"):
        parse_subghz_command("subghz:key=0x123456,freq")


def test_parse_subghz_file_command_key_value_success():
    parsed = parse_subghz_file_command("subghz-file:path=/ext/subghz/test.sub,repeat=2,antenna=1")
    assert parsed == {
        "path": "/ext/subghz/test.sub",
        "repeat": 2,
        "antenna": 1,
    }


def test_parse_subghz_file_command_positional_success():
    parsed = parse_subghz_file_command("subghz-file:/ext/subghz/test.sub,3,0")
    assert parsed == {
        "path": "/ext/subghz/test.sub",
        "repeat": 3,
        "antenna": 0,
    }


def test_parse_subghz_file_command_rejects_non_ext_path():
    with pytest.raises(ValueError, match="must start with"):
        parse_subghz_file_command("subghz-file:path=/int/subghz/test.sub,repeat=1")


def test_parse_subghz_file_command_rejects_whitespace_path():
    with pytest.raises(ValueError, match="must not contain whitespace"):
        parse_subghz_file_command("subghz-file:path=/ext/subghz/test file.sub,repeat=1")


def test_parse_subghz_file_command_key_value_includes_original_reason():
    with pytest.raises(ValueError, match="missing '='"):
        parse_subghz_file_command("subghz-file:path=/ext/subghz/test.sub,repeat")


@pytest.mark.parametrize("ctrl", ["\x7f", "\x08", "\x03", "\x1b", "\x15"])
def test_parse_subghz_file_command_rejects_control_chars(ctrl):
    # Line-editing keys would let the path rewrite the Flipper CLI command line.
    with pytest.raises(ValueError, match="control characters"):
        parse_subghz_file_command(f"subghz-file:path=/ext/{ctrl * 25}vibro,repeat=1")
