import logging
import os

from py_experimenter.config import DatabaseCfg, Keyfield
from py_experimenter.database_connector_lite import DatabaseConnectorLITE
from py_experimenter.result_processor import ResultProcessor


def _make_sqlite_config(db_path: str, table_name: str = "exp_table") -> DatabaseCfg:
    logger = logging.getLogger("test_process_logs")
    return DatabaseCfg(
        provider="sqlite",
        database_name=db_path,
        table_name=table_name,
        result_timestamps=False,
        keyfields={"value": Keyfield("value", "int", [1, 2])},
        resultfields={"sin": "float"},
        logtables={
            f"{table_name}__log": {"test": "int"},
            f"{table_name}__log2": {"test": "int"},
        },
        logger=logger,
    )


def test_process_logs_same_dict_twice_same_table(tmp_path):
    logger = logging.getLogger("test_process_logs")
    config = _make_sqlite_config(os.path.join(str(tmp_path), "test_db"))
    connector = DatabaseConnectorLITE(config, False, logger)
    connector.create_table_if_not_existing()

    processor = ResultProcessor(config, connector, 1, logger)
    log_entry = {"test": 42}

    processor.process_logs({"log": log_entry})
    assert log_entry == {"test": 42}

    processor.process_logs({"log": log_entry})
    assert log_entry == {"test": 42}

    df = connector.get_table("exp_table__log")
    assert len(df) == 2
    assert df["test"].tolist() == [42, 42]
    assert df["experiment_id"].tolist() == [1, 1]


def test_process_logs_same_dict_different_tables_and_experiments(tmp_path):
    logger = logging.getLogger("test_process_logs")
    db_path = os.path.join(str(tmp_path), "test_db")

    config_a = _make_sqlite_config(db_path, table_name="table_a")
    connector_a = DatabaseConnectorLITE(config_a, False, logger)
    connector_a.create_table_if_not_existing()

    config_b = _make_sqlite_config(db_path, table_name="table_b")
    connector_b = DatabaseConnectorLITE(config_b, False, logger)
    connector_b.create_table_if_not_existing()

    processor_a = ResultProcessor(config_a, connector_a, 10, logger)
    processor_b = ResultProcessor(config_b, connector_b, 20, logger)

    shared_entry = {"test": 7}
    processor_a.process_logs({"log": shared_entry, "log2": shared_entry})
    processor_b.process_logs({"log": shared_entry})

    assert shared_entry == {"test": 7}
    assert connector_a.get_table("table_a__log")["experiment_id"].tolist() == [10]
    assert connector_a.get_table("table_a__log2")["experiment_id"].tolist() == [10]
    assert connector_b.get_table("table_b__log")["experiment_id"].tolist() == [20]


def test_process_logs_staggered_same_dict_preserves_values(tmp_path):
    logger = logging.getLogger("test_process_logs")
    config = _make_sqlite_config(os.path.join(str(tmp_path), "test_db"))
    connector = DatabaseConnectorLITE(config, False, logger)
    connector.create_table_if_not_existing()

    processor = ResultProcessor(
        config, connector, 5, logger, stagger_logging=True, log_every_n_seconds=60
    )
    log_entry = {"test": 1}

    processor.process_logs({"log": log_entry})
    log_entry["test"] = 2
    processor.process_logs({"log": log_entry})
    processor.write_logs(force_write=True)

    df = connector.get_table("exp_table__log")
    assert df["test"].tolist() == [1, 2]
