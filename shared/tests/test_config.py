from shared.config import Settings


def test_mock_mode_defaults_true_so_the_stack_runs_with_no_credentials():
    settings = Settings(_env_file=None)
    assert settings.mock_mode is True


def test_allowed_numbers_list_parses_and_trims_csv():
    settings = Settings(_env_file=None, allowed_caller_numbers=" +491701234567, +491709999999 ,,")
    assert settings.allowed_numbers_list() == ["+491701234567", "+491709999999"]


def test_allowed_numbers_list_empty_by_default():
    settings = Settings(_env_file=None)
    assert settings.allowed_numbers_list() == []
