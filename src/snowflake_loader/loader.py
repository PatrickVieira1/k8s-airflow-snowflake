import snowflake.connector

from snowflake_loader.config import SnowflakeConfig

INSERT_SAMPLE = """
INSERT INTO SAMPLE_DATA (name, created, status)
VALUES (%s, CURRENT_TIMESTAMP, TRUE)
"""


def connect(config):
    return snowflake.connector.connect(
        user=config.user,
        password=config.password,
        account=config.account,
        warehouse=config.warehouse,
        database=config.database,
        schema=config.schema,
    )


def insert_sample_row(connection, name):
    cursor = connection.cursor()
    try:
        cursor.execute(INSERT_SAMPLE, (name,))
        connection.commit()
    finally:
        cursor.close()


def main():
    config = SnowflakeConfig.from_env()
    connection = connect(config)
    try:
        insert_sample_row(connection, 'Joao Kuberlitos')
        print('Row inserted into SAMPLE_DATA')
    finally:
        connection.close()


if __name__ == '__main__':
    main()
