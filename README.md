# SearchPal · Campus Accessibility Explorer

SearchPal helps students find campus facilities and study spaces, check recorded accessibility information, and report barriers for review.

<img width="621" height="586" alt="Screenshot 2026-12-08 230722" src="https://github.com/user-attachments/assets/40e3665c-b5fa-4399-862b-950a13148df6" />




Advanced Web Mapping CA2 · Django, Django REST Framework, GeoDjango, PostgreSQL/PostGIS, Leaflet, OpenStreetMap and Docker.


## Try it in two minutes

| Task | Steps |
| --- | --- |
| Find a place by name | Open **Facilities**, select **Across all campuses** and **Restaurant**, then search for `Sasta`. Select the result to open its map pop-up. |
| Find study spaces near Tallaght | Select **Tallaght Campus Area**, open **Study spaces**, choose **Demo Eircode** and enter `D24 TNP8`. Select **Find study spaces** to see two nearby libraries. |
| Check accessibility details | Open a marker to see recorded step-free access, notes and a photo where available. |
| Install SearchPal | Open the live site in Microsoft Edge, select its install icon, and launch SearchPal from the installed app icon. |

## Search and place details

### Facilities

Search by name or category. The **Search from** dropdown controls the search scope independently of the campus displayed on the map.

<img width="802" height="682" alt="Screenshot 2026-12-08 230846" src="https://github.com/user-attachments/assets/d4f081ba-c8a0-4984-a62c-db44ad398643" />


<details>
<summary>More facility searches and photo pop-ups</summary>

| Example | Screenshot |
| --- | --- |
| Social gathering spaces | [Four results including Maynooth Students’ Union]| <img width="802" height="682" alt="Screenshot 2026-12-08 230846" src="https://github.com/user-attachments/assets/0c748b56-dccc-41cd-b1f7-62daba638b26" />

| Restaurants | [Five results including Sasta By The River]<img width="802" height="682" alt="Screenshot 2026-12-08 230846 - Copy (2)" src="https://github.com/user-attachments/assets/709a333a-f848-4282-8f72-584282f4ae03" />
 |
| Lifts | [Three lift records in the demo dataset] <img width="811" height="712" alt="Screenshot 2026-12-08 230925" src="https://github.com/user-attachments/assets/14104b47-cea7-45c6-a03d-600baa3ef312" />
 |


</details>

### Study spaces

Use the selected campus, your current location, or a supported demo Eircode as the search origin. In this example, `D24 TNP8` returns the County Library and TU Dublin Tallaght Library, ordered by distance from the demo location.


[View the TU Dublin Tallaght Library pop-up] <img width="811" height="712" alt="Screenshot 2026-12-08 230925" src="https://github.com/user-attachments/assets/34822403-bfc6-4212-aa6b-e4af1d3d8248" />


### Directions and community reports

| Feature | Screenshot |
| --- | --- |
| Directions and sharing | [Walking and public transport directions and the Copy place link button] <img width="646" height="501" alt="Screenshot 2026-12-08 231245" src="https://github.com/user-attachments/assets/05ecdd0b-fc52-4a17-afcc-e56a7956a1db" />
 |
| Crowd reporting | <img width="545" height="441" alt="Screenshot 2026-12-08 231252" src="https://github.com/user-attachments/assets/945b5c9b-f0a4-46bf-9f62-36406481fba5" />

 |
| Community ratings | [A saved star rating and the community average] <img width="541" height="524" alt="Screenshot 2026-12-08 231306" src="https://github.com/user-attachments/assets/dd23ac6f-8097-4f3c-89d9-2449f7c2e1bc" />
 |
| Accessibility reporting | <img width="646" height="501" alt="Screenshot 2026-12-08 231245" src="https://github.com/user-attachments/assets/6a30cd67-d543-4fb4-8895-a21c627d25e5" |

## PWA and Render deployment

### App installation

SearchPal serves its [web app manifest] <img width="958" height="762" alt="Screenshot 2026-12-08 221133" src="https://github.com/user-attachments/assets/86e1701d-b67a-4533-9559-b70bb1175888" />
 over HTTPS. The manifest defines the start page, standalone display mode, and 192px and 512px icons. Installation and standalone launch were verified in Microsoft Edge on Windows. Map tiles, searches and reports require a connection.

![Microsoft Edge confirming SearchPal was installed from the Render site] <img width="942" height="806" alt="Screenshot 2026-12-08 222437" src="https://github.com/user-attachments/assets/d58acfd8-a940-48d6-a1a7-2b796ae6d8c0" />


- [Local manifest request returning HTTP 200] <img width="958" height="762" alt="Screenshot 2026-12-08 221133" src="https://github.com/user-attachments/assets/e4b5d385-e909-4cfd-9a03-7a128a487598" />

- [Live manifest preview in Edge DevTools] <img width="959" height="855" alt="Screenshot 2026-12-08 222318" src="https://github.com/user-attachments/assets/7f3d3665-f8f8-4777-a2aa-f33f6bb291fd" />


### Docker on Render

Render builds the Django service from the [Dockerfile](Dockerfile) on the `ca2-development` branch. The image installs the native GIS libraries for GeoDjango. Its startup command applies migrations, seeds the Tallaght demo libraries, collects static files and starts Gunicorn. The web service connects to a separate Render PostgreSQL database with PostGIS enabled.

Django reads the database connection from `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` and `POSTGRES_PORT`. Configure these variables and `DJANGO_SECRET_KEY` in the Render service and set `DJANGO_DEBUG=False`.

![Render logs showing the Dockerfile and Python base image being loaded] <img width="630" height="504" alt="Screenshot 2026-12-08 215206" src="https://github.com/user-attachments/assets/bdc40d69-3a59-4d8b-a26a-1c800d58e436" />


## Run locally

Requires Docker with Docker Compose. Run these commands from the directory containing [docker-compose.yaml](docker-compose.yaml).

1. Copy [`.env.example`](.env.example) to `.env` and replace the example passwords and Django secret key with local values.

   ```powershell
   Copy-Item .env.example .env
   ```

   On Linux or macOS, use `cp .env.example .env`.

2. Build the Django container, start the services, apply migrations and seed the demo data.

   ```sh
   docker compose up -d --build
   docker compose exec web python manage.py migrate
   docker compose exec web python manage.py seed_demo
   docker compose exec web python manage.py seed_tallaght_libraries
   ```

3. Open [the local app](http://localhost:8000/). The local seed commands create a smaller dataset. For the Tallaght example, select **TU Dublin Tallaght** in the campus dropdown.

4. To use [Django admin](http://localhost:8000/admin/), create a local account with `docker compose exec web python manage.py createsuperuser`.

Compose runs the Django web server, PostGIS and [pgAdmin](http://localhost:5050/). The `postgres_data` named volume persists the local database between container restarts.

## Architecture and code

The browser sends search parameters to Django, which validates the input and queries PostGIS through GeoDjango. Django returns GeoJSON, and Leaflet draws the results over OpenStreetMap. Facility locations are points and campus boundaries are polygons in WGS 84 (SRID 4326). GeoJSON point coordinates are ordered longitude, then latitude.

| File | What to look for |
| --- | --- |
| [campus/models.py](campus/models.py) | Facility points, campus polygons, place ratings and reports linked to facilities. |
| [campus/serializers.py](campus/serializers.py) | Validation of coordinates, radius, category, campus and sort options. |
| [campus/views.py](campus/views.py) | Search queries, GeoJSON responses, ratings and report endpoints. |
| [campus/templates/campus/map.html](campus/templates/campus/map.html) | Search forms, Leaflet rendering and interactive place pop-ups. |
| [campus/tests.py](campus/tests.py) | Spatial query and GeoJSON tests. |

### API examples

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/areas/` | List campus boundaries as GeoJSON. |
| GET | `/api/facilities/?category=restaurant&q=Sasta` | Search facility names and categories across campuses. |
| GET | `/api/facilities/nearby/` | Find facilities within a radius in metres of `lat` and `lon`. |
| GET | `/api/areas/<id>/facilities/` | List facilities assigned to the campus and unassigned facilities inside its boundary. |
| GET | `/api/demo-eircode/?eircode=D24%20TNP8` | Resolve a supported demo Eircode. |
| GET, POST | `/api/facilities/<id>/ratings/` | Read the community rating or submit a star rating. |
| GET, POST | `/api/facilities/<id>/crowd-reports/` | Read or submit a crowd report. |
| POST | `/api/facilities/<id>/accessibility-issues/` | Submit an issue and an optional note for staff review. |

## Tests

```sh
docker compose exec web python manage.py check
docker compose exec web python manage.py test --keepdb
```

## Limitations and credits

- Records labelled as demo data may use approximate or synthetic locations. Verify current accessibility with the venue before travelling.
- The demo Eircode lookup supports `D24 FKT9` and `D24 TNP8`.
- Search distances are straight-line distances. Walking and public transport directions open in Google Maps.
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The map is rendered with [Leaflet](https://leafletjs.com/).
