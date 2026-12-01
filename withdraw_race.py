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
        row = conn.execute( # just found out that RETURNING existed [seems good :) ]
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
        # 1-2. own connection + transaction ; read balance
        row = conn.execute(
            "SELECT balance from accounts WHERE name = 'Caio';"
        ).fetchone()
        balance = row[0]
        print(f"{label} reads R${balance}")

        # 3. wait until the other client has also read
        barrier.wait()

        balance = row[0]
        if balance < 0: # To show that this won't trigger!!
            raise ValueError("Account balance cannot be negative")

        # 4-5. subtract 80 from the value YOU read, then UPDATE
        withdraw_ammount = 80
        conn.execute(
            "UPDATE accounts SET balance = balance - %s WHERE name = 'Caio';",
            (withdraw_ammount,),
        )

        balance = conn.execute(
            "SELECT balance from accounts WHERE name = 'Caio';"
        ).fetchone()[0]

        # 6
        print(f"withdraw {label} wrote {balance}")
        # 7. commit when leaving `with`

if __name__ == "__main__":
    main()



