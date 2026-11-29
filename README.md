  # pessimistic-optimistic-locks
  Handmade code, I'm really trying to learn things by thinking and typing. (I hate to write READMEs)

  Two requests read the same account at $100. Each subtracts $80 and saves. Both writes succeed. The balance 
  is $20. One withdrawal is gone, and the application reported success. That is a lost update: the gap 
  between a read and a later write, where someone else commits in the middle. Pessimistic and optimistic 
  locking close that gap in different ways.
  ## Pessimistic
  Lock the row, then read it, then decide, then write, then release the lock. The other transaction waits.
  - **Simple.** One rule: whoever holds the lock proceeds. The waiter runs that same path once the lock is 
  free.
  - **Secure.** For the whole critical section, no other transaction can change the row. The balance you 
  checked is the balance you write. This is integrity of the data, not authentication.
  - **No lost update.** The second withdrawal reads $20. The `$80` check fails. It never saves a result 
  computed from the old `$100`.
  - **Consistency, when the rule cannot bend.** Holding the lock is how the check survives until commit.
    - **Money.** Two `$80` withdrawals from `$100` must not both succeed. A transfer is stricter: debit one 
  account and credit the other together. If only the debit commits, the money is gone. Both accounts stay 
  locked until both sides are written.
    - **Stock.** One unit left, two checkouts. Both read `1` and both sell it. You have taken payment for a 
  unit you cannot ship.
    - **A bid.** The high bid is `$50`. A slower request still holding `$40` saves last. The auction moves 
  backwards.
    - **A dose.** One clinician writes `10mg`, another writes `5mg`, and the last save wins. The chart shows 
  a dose that was not the agreed final value.
    - **A room on a given night.** Two guests book the same empty room. The rule lives on the room and the 
  night, so the lock (or a unique key) has to sit there too.
  The costs:
  - **Deadlocks.** Alice sends money from A to B and locks A, then B. Bob sends money from B to A and locks 
  B, then A. Each holds the account the other needs, and nothing commits until one transaction is cancelled 
  and retried. Taking locks in a fixed order (lower account id first) keeps that cycle from forming. A lock 
  timeout is the other way out: the waiter gives up and retries the whole transaction.
  - **Scalability.** A lock is a queue. Ten transactions on one hot account finish one at a time, so 
  throughput is the speed of a single critical section. The queue gets worse when the lock is held while a 
  person fills a form, a remote call runs, or a transaction stays open across requests. Those waiters occupy 
  database connections. Fill the pool and new work cannot start, including work on rows nobody was locking. 
  This stays healthy when the lock is taken, used, and released inside a short transaction.
  ## Optimistic
  Read the row and its version. Do the work with no lock. On save, write only if the version is still the one
  you read: `update ... where id = ? and version = 7`. A concurrent save has moved it to `8`, your update 
  changes nothing, and you find out.
  - **Non-blocking.** Other readers and writers proceed while you compute, and while a user sits on a form.
  - **Scales when clashes are rare.** A profile, a ticket, a product description, an ordinary CRUD screen: 
  almost every save is still the first save since that read. A thousand different rows proceed together.
  - **High throughput on that shape.** The database commits independent writes. The extra cost shows up only 
  on the requests that actually collide.
  The costs:
  - **Retries.** A failed save runs again from the current row: read the new version, redo the decision, 
  write if the version still matches. A withdrawal that was legal at `$100` may be illegal at `$20`. The 
  retry has to notice. Saving the `$20` computed on the first attempt writes a stale result over the winner, 
  and the lost update is back.
  - **Complexity.** You store a version, you treat "zero rows updated" as a result, you cap the attempts, and
  you decide what a person sees when their edit collided. The pessimistic path has none of that machinery.
  - **Lost updates, when the collision is ignored.** The version check is the protection. Saving over a newer
  row drops the other write. On a quiet CRUD app that collision is uncommon, which is why the pattern is 
  cheap there. On one hot row — one balance, the last ticket, a global counter — almost every save collides, 
  the retries pile up, and a short pessimistic transaction does less work.
  ## Choosing
  Use a pessimistic lock when the transaction is short and the rule must hold: balances, stock, bids, doses, 
  bookings. Lock every row the rule depends on, in a stable order, and release on commit.
  Use an optimistic version when a person sits between the read and the save, or when writes are spread 
  across many rows. Plan for a retry that starts from the new row, and for a conflict on screen when a human 
  typed the value.
  A single guarded statement covers the small case: `update accounts set balance = balance - 80 where id = ? 
  and balance >= 80`. The row lock lasts for that statement. A "only one booking" rule can be a unique key on
  room and night.