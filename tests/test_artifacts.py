from scripts.validate_artifacts import main


def test_all_artifacts_exist_and_load():
    assert main() == 0
