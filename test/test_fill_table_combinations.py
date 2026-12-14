import logging
import os

from py_experimenter.config import DatabaseCfg, Keyfield
from py_experimenter.database_connector_lite import DatabaseConnectorLITE
from py_experimenter.utils import combine_fill_table_parameters


def _make_config(db_path: str) -> DatabaseCfg:
    logger = logging.getLogger("test_fill_table_combinations")
    return DatabaseCfg(
        provider="sqlite",
        database_name=db_path,
        table_name="exp_table",
        result_timestamps=False,
        keyfields={
            "a": Keyfield("a", "int", None),
            "b": Keyfield("b", "int", None),
            "c": Keyfield("c", "int", None),
        },
        resultfields={"res": "float"},
        logtables={},
        logger=logger,
    )


def test_fill_table_from_mixed_key_order_combinations(tmp_path):
    logger = logging.getLogger("test_fill_table_combinations")
    config = _make_config(os.path.join(str(tmp_path), "test_db"))
    connector = DatabaseConnectorLITE(config, False, logger)
    connector.create_table_if_not_existing()

    rows = combine_fill_table_parameters(
        list(config.keyfields.keys()),
        {"c": [10]},
        [
            {"a": 1, "b": 2},
            {"b": 4, "a": 3},
        ],
    )
    connector.fill_table(rows)

    df = connector.get_table().sort_values("a").reset_index(drop=True)
    assert df["a"].tolist() == [1, 3]
    assert df["b"].tolist() == [2, 4]
    assert df["c"].tolist() == [10, 10]


def test_fill_table_with_rows_mixed_key_order(tmp_path):
    logger = logging.getLogger("test_fill_table_combinations")
    config = _make_config(os.path.join(str(tmp_path), "test_db"))
    connector = DatabaseConnectorLITE(config, False, logger)
    connector.create_table_if_not_existing()

    connector.fill_table(
        [
            {"a": 1, "b": 2, "c": 10},
            {"c": 20, "b": 4, "a": 3},
        ]
    )

    df = connector.get_table().sort_values("a").reset_index(drop=True)
    assert df["a"].tolist() == [1, 3]
    assert df["b"].tolist() == [2, 4]
    assert df["c"].tolist() == [10, 20]
