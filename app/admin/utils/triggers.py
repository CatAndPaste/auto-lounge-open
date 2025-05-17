import asyncpg


async def init_triggers_pg(settings):
    conn = await asyncpg.connect(
        user=settings.postgres_user,
        password=settings.postgres_password,
        database=settings.postgres_db,
        host=settings.postgres_host,
        port=settings.postgres_port,
    )
    DDL = """
    CREATE OR REPLACE FUNCTION notify_new_message()
    RETURNS trigger AS $$
    BEGIN
        PERFORM pg_notify(
            'new_message',
            json_build_object(
              'id',         NEW.id,
              'user_id',    NEW.user_id,
              'request_id', NEW.request_id,
              'conv_key',   NEW.user_id||':'||coalesce(NEW.request_id,0),
              'direction',  NEW.direction,
              'type',       NEW.type,
              'content',    left(NEW.content, 256),
              'created_at', NEW.created_at
            )::text
          );
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_notify_new_message ON messages;
    CREATE TRIGGER trg_notify_new_message
    AFTER INSERT ON messages
    FOR EACH ROW EXECUTE FUNCTION notify_new_message();
    
    CREATE OR REPLACE FUNCTION notify_message_update()
    RETURNS trigger AS $$
    BEGIN
      IF NEW.status IS DISTINCT FROM OLD.status THEN
        PERFORM pg_notify(
          'message_update',
          json_build_object(
            'id',     NEW.id,
            'status', NEW.status
          )::text
        );
      END IF;
      RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    
    DROP TRIGGER IF EXISTS trg_notify_message_update ON messages;
    CREATE TRIGGER trg_notify_message_update
    AFTER UPDATE OF status ON messages
    FOR EACH ROW EXECUTE FUNCTION notify_message_update();
    """
    await conn.execute(DDL)
    await conn.close()
