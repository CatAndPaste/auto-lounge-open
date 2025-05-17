import asyncpg


_NEW_REQ_CH = "new_request"
_REQ_UPD_CH = "request_status"
_NEW_ORD_CH = "new_order"
_ORD_UPD_CH = "order_status"


async def init_triggers_pg(cfg) -> None:
    """
      new_request: AFTER INSERT  ON requests
      request_status: AFTER UPDATE OF status ON requests
      new_order: AFTER INSERT  ON orders
      order_status: AFTER UPDATE OF status ON orders
    """
    conn = await asyncpg.connect(
        user=cfg.postgres_user,
        password=cfg.postgres_password,
        database=cfg.postgres_db,
        host=cfg.postgres_host,
        port=cfg.postgres_port,
    )

    # requests
    await conn.execute(f"""
    CREATE OR REPLACE FUNCTION tg_notify_new_request() RETURNS trigger AS $$
    BEGIN
      PERFORM pg_notify(
        '{_NEW_REQ_CH}',
        json_build_object(
          'id', NEW.id,
          'num', NEW.num,
          'user_id', NEW.user_id,
          'description', NEW.description
        )::text
      );
      RETURN NEW;
    END; $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_new_request ON requests;
    CREATE TRIGGER trg_new_request
      AFTER INSERT ON requests
      FOR EACH ROW EXECUTE FUNCTION tg_notify_new_request();
    """)

    await conn.execute(f"""
    CREATE OR REPLACE FUNCTION tg_notify_request_status() RETURNS trigger AS $$
    BEGIN
      IF NEW.status IS DISTINCT FROM OLD.status THEN
        PERFORM pg_notify(
          '{_REQ_UPD_CH}',
          json_build_object(
            'id', NEW.id,
            'num', NEW.num,
            'user_id', NEW.user_id,
            'old_status', OLD.status,
            'new_status', NEW.status
          )::text
        );
      END IF;
      RETURN NEW;
    END; $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_request_status ON requests;
    CREATE TRIGGER trg_request_status
      AFTER UPDATE OF status ON requests
      FOR EACH ROW EXECUTE FUNCTION tg_notify_request_status();
    """)

    # orders
    await conn.execute(f"""
    CREATE OR REPLACE FUNCTION tg_notify_new_order() RETURNS trigger AS $$
    BEGIN
      PERFORM pg_notify(
        '{_NEW_ORD_CH}',
        json_build_object(
          'id', NEW.id,
          'request_id', NEW.request_id,
          'user_id',  (SELECT user_id FROM requests WHERE id=NEW.request_id),
          'total_price', NEW.total_price
        )::text
      );
      RETURN NEW;
    END; $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_new_order ON orders;
    CREATE TRIGGER trg_new_order
      AFTER INSERT ON orders
      FOR EACH ROW EXECUTE FUNCTION tg_notify_new_order();
    """)

    await conn.execute(f"""
    CREATE OR REPLACE FUNCTION tg_notify_order_status() RETURNS trigger AS $$
    BEGIN
      IF NEW.status IS DISTINCT FROM OLD.status THEN
        PERFORM pg_notify(
          '{_ORD_UPD_CH}',
          json_build_object(
            'id', NEW.id,
            'request_id', NEW.request_id,
            'user_id',  (SELECT user_id FROM requests WHERE id=NEW.request_id),
            'old_status', OLD.status,
            'new_status', NEW.status
          )::text
        );
      END IF;
      RETURN NEW;
    END; $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_order_status ON orders;
    CREATE TRIGGER trg_order_status
      AFTER UPDATE OF status ON orders
      FOR EACH ROW EXECUTE FUNCTION tg_notify_order_status();
    """)

    await conn.close()
