from store import Store


def test_what_is_saved_can_be_loaded(tmp_path):
    store = Store(str(tmp_path / "prices.json"))
    store.save({1767261600: 2.5, 1767262500: -0.5})
    store.save({1767261600: 3.5})  # replaces the old file
    assert store.load() == {1767261600: 3.5}
    assert list(tmp_path.iterdir()) == [tmp_path / "prices.json"]


def test_missing_or_damaged_file_gives_an_empty_list(tmp_path):
    path = tmp_path / "prices.json"
    store = Store(str(path))
    assert store.load() == {}
    for damaged in ('[[1767261600, 2.', '{"a": 1}', '[[1, "x"]]', ""):
        path.write_text(damaged)
        assert store.load() == {}


def test_impossible_stored_prices_are_left_out(tmp_path):
    path = tmp_path / "prices.json"
    path.write_text("[[900, 1e400], [1800, 5.0]]")
    assert Store(str(path)).load() == {1800: 5.0}


def test_failing_save_does_not_raise(tmp_path):
    Store(str(tmp_path / "no" / "such" / "folder.json")).save({900: 1.0})
