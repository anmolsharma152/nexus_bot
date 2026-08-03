"""CommerceCortex — Database initialization script."""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import psycopg
from langgraph.checkpoint.postgres import PostgresSaver

def main():
    load_dotenv()
    db_uri = os.getenv("DB_URI")
    
    if not db_uri:
        print("ERROR: DB_URI environment variable is not set.")
        print("Please set it in your .env file or environment.")
        sys.exit(1)
        
    db_dir = Path(__file__).parent
    schema_path = db_dir / "schema.sql"
    seed_path = db_dir / "seed.sql"
    
    try:
        print("Connecting to database...")
        with psycopg.connect(db_uri, autocommit=True) as conn:
            
            # 1. Execute schema
            print("Executing schema.sql...")
            with open(schema_path, "r") as f:
                conn.execute(f.read())
                
            # 2. Execute seed data
            print("Executing seed.sql...")
            with open(seed_path, "r") as f:
                conn.execute(f.read())
                
            # 3. Setup LangGraph PostgresSaver
            print("Setting up LangGraph PostgresSaver checkpoints...")
            checkpointer = PostgresSaver(conn)
            checkpointer.setup()
            
            print("Database initialization completed successfully!")
            
    except psycopg.Error as e:
        print(f"Database error occurred: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
