import requests
import pandas as pd
import datetime
import time
from sqlalchemy import create_engine
import os

USER = os.getenv("DB_USER", "root_user")
PASSWORD = os.getenv("DB_PASSWORD", "root_password")
HOST = os.getenv("DB_HOST", "127.0.0.1") 
PORT = os.getenv("DB_PORT", "5433")
DATABASE = os.getenv("DB_NAME", "earthquake")

connection_string = f"postgresql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DATABASE}"
engine = create_engine(connection_string)


url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson"

print("Starting automated earthquake ETL pipeline...")

while True:
    try:
        print(f"\n[{pd.Timestamp.now()}] Fetching new earthquake data...")
        response = requests.get(url)

        if response.status_code == 200:
            data = response.json()
            
            # Defensive check: What if there were no earthquakes this hour?
            if len(data["features"]) == 0:
                print("No new earthquakes recorded in the past hour.")
            else:
                # TRANSFORM
                df = pd.json_normalize(data["features"])[
                    [
                        "properties.mag",
                        "properties.time",
                        "properties.place",
                        "properties.status"
                    ]
                ]

                df["properties.time"] = pd.to_datetime(df["properties.time"], unit="ms")
                df[['Date', 'Time']] = df['properties.time'].dt.strftime('%Y-%m-%d %H:%M:%S').str.split(' ', expand=True)
                df = df.drop('properties.time', axis=1)
                
                df = df.rename(columns={
                    "properties.mag": "Magnitude",
                    "properties.place": "Location",
                    "properties.status": "Status"
                })

                # LOAD (Notice 'append' instead of 'replace')
                df.to_sql(
                    name='earthquakes', 
                    con=engine, 
                    if_exists='append',   
                    index=False            
                )

                print(f"Success! Pushed {len(df)} new records to PostgreSQL.")
                print(df.head())
                
        else:
            print(f"Failed to retrieve data. Status code: {response.status_code}")

    except requests.exceptions.RequestException as e:
        # Handles network issues like connection dropouts without crashing the script
        print(f"A network error occurred: {e}")
    except Exception as e:
        # Catch-all so a random bug doesn't permanently kill your automated pipeline
        print(f"An unexpected error occurred: {e}")

    time.sleep(60)  # Sleep for 1 minute before fetching new data