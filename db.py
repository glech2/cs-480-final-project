import os

import psycopg2


def get_db():
    return psycopg2.connect(
        dbname="480-Final-Project",
        user="postgres",
        password="Revlonbah!23",
        host="localhost",
        port="5432"
    )


# source venv/bin/activate
# export DB_NAME=hotel_db
# export DB_USER=postgres
# export DB_PASSWORD='YOUR_REAL_POSTGRES_PASSWORD'
# export DB_HOST=127.0.0.1
# export DB_PORT=5432
# python app.py