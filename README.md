# Delivery Intelligence
A personal, aggregated look at delivery work in Melbourne. Earnings, operating-cost scenarios, incentives and geographic activity. Historical records from a single delivery worker; not a measure of demand across the whole city.

Live interactive dashboard: https://datavery-delivery.streamlit.app/

The public dataset contains daily financial totals and separate all-period geographic, merchant and time aggregates. No customer addresses, individual trip records, identifiers or exact timestamps are included. All matched street groups may appear in the delivery-frequency map, including single visits; groups with fewer than three activities publish counts only. Other geographic aggregates retain their minimum of three activities. Separate aggregations may cover different subsets. Street points represent public road midpoints, not delivery addresses. Flows are connections between recorded destination suburbs, not routes. Operating costs are adjustable estimates, not actual expenses or after-tax profit.

Street geometry: Vicmap Transport, State of Victoria, CC BY 4.0 (https://discover.data.vic.gov.au/dataset/vicmap-transport). Locality reference: GeoNames, CC BY 3.0 (https://www.geonames.org/export/zip/). Geometry subset and aggregated activity indicators derived from the source. Basemap attribution is provided by the map.

Run: `python -m pip install -r requirements.txt` then `python -m streamlit run app.py`.
