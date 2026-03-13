Utilisation rapide d'Alembic :

1. `alembic revision --autogenerate -m "init"`
2. `alembic upgrade head`

Tant que `AUTO_CREATE_TABLES=true`, l'application peut encore démarrer en mode local
sans migration préalable. En production, désactiver ce bootstrap et utiliser Alembic.
