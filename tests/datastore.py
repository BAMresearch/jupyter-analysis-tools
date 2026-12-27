from pathlib import Path
from unittest.mock import Mock

import pytest

from jupyter_analysis_tools.datastore import DataStore


@pytest.fixture
def store():
    # Exercise file comparisons without connecting to an openBIS server.
    store = DataStore.__new__(DataStore)
    store.ds = Mock()
    return store


def remote_dataset(contents):
    dataset = Mock()

    def download(destination):
        (Path(destination) / "sample.txt").write_text(contents)

    dataset.download.side_effect = download
    return dataset


@pytest.mark.parametrize("replace", [False, True])
def test_upload_returns_saved_dataset(store, tmp_path, replace):
    source = tmp_path / "sample.txt"
    source.write_text("new")
    old = remote_dataset("old")
    obj = Mock()
    obj.get_datasets.side_effect = [[old] if replace else [], []]

    result = store.uploadDataset(obj, "RAW", [source])

    if replace:
        old.delete.assert_called_once()
    store.ds.new_dataset.assert_called_once_with(
        type="RAW", collection=obj.collection, object=obj, files=[source]
    )
    assert result is store.ds.new_dataset.return_value
    result.save.assert_called_once_with()


def test_upload_returns_matching_dataset_and_removes_stale_copy(store, tmp_path):
    source = tmp_path / "sample.txt"
    source.write_text("new")
    existing = remote_dataset("new")
    stale = remote_dataset("old")
    obj = Mock()
    obj.get_datasets.side_effect = [[existing, stale], [existing]]

    result = store.uploadDataset(obj, "RAW", [source])

    assert result is existing
    existing.delete.assert_not_called()
    stale.delete.assert_called_once()
    store.ds.new_dataset.assert_not_called()


def test_upload_without_files_does_nothing(store):
    obj = Mock()
    assert store.uploadDataset(obj, "RAW") is None
    obj.get_datasets.assert_not_called()
    store.ds.new_dataset.assert_not_called()
