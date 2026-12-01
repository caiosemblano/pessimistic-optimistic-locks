import psycopg
# I need to do things in parallel to work
import threading

DSN = "postgresql://root:root@localhost:5444/bank-account"
barrier = threading.Barrier(2)


def main() -> None:
    reset()
    t1 = threading.Thread(target=withdraw, args=("Caio from phone 1",))
    t2 = threading.Thread(target=withdraw, args=("Caio from phone 2",))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    with psycopg.connect(DSN) as conn:
        final = conn.execute(
            "SELECT id, name, balance FROM accounts WHERE name = 'Caio';"
        ).fetchone()
        print(f"Final: {final}")


def reset():
    with psycopg.connect(DSN) as conn:
        row = conn.execute(  # just found out that RETURNING existed [seems good :) ]
            """
            DELETE FROM accounts 
                WHERE name = 'Caio'
                RETURNING id;

            INSERT INTO accounts (id, name, balance)
                VALUES (1, 'Caio', 100)
                RETURNING *;
            """
        ).fetchone()
        print(f"reset {row}")


def withdraw(label: str) -> None:
    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            with conn.transaction():
                row = cur.execute(
                    "SELECT balance FROM accounts WHERE name = 'Caio' FOR UPDATE;"
                ).fetchone()

                if row is None:
                    raise ValueError("Account not found") # Or Caio not found
                withdraw_ammount = 80
                balance = row[0]
                if balance < withdraw_ammount:
                    raise ValueError("Account balance cannot be negative")


                conn.execute(
                    "UPDATE accounts SET balance = balance - %s WHERE name = 'Caio';",
                    (withdraw_ammount,),
                )

if __name__ == "__main__":
    main()



