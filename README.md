# Archivision

Application de rendu photoréaliste architectural avec IA.

## Features

### Système Standard
- Rendu extérieur : amélioration photoréaliste de rendus 3D
- Virtual staging intérieur : meublage automatique de pièces vides

### Système PRO (Multi-ControlNet)
- Rendu extérieur PRO : fidélité 95-98% avec Depth + Canny + IP-Adapter
- Virtual staging PRO : préservation géométrie maximale

## Stack Technique

**Backend :**
- Python (FastAPI)
- Replicate API
- Multi-ControlNet SDXL
- Depth extraction (MiDaS)
- IP-Adapter

**Frontend :**
- React/Next.js

## Installation
```bash
# Backend
cd backend
pip install -r requirements.txt

# Variables d'environnement
cp .env.example .env
# Ajouter REPLICATE_API_TOKEN dans .env

# Lancer
uvicorn app.main:app --port 8010
```

## API Endpoints

### Système Standard
- `POST /api/generations/exterior` - Rendu extérieur standard
- `POST /api/generations/interior` - Virtual staging standard

### Système PRO
- `POST /api/pro/render/exterior` - Rendu extérieur professionnel
- `POST /api/pro/render/interior` - Virtual staging professionnel

## Coûts

- Standard : ~$0.01/image
- PRO : ~$0.065/image

## Status

🚧 En développement
