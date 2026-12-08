<p align="center">
  <img src="custom_components/spalink_bestway/brand/icon.png" width="96" alt="Icône SpaLink">
</p>

# SpaLink for Bestway

Pilotez votre spa Bestway depuis Home Assistant, sans compte Bestway pour les modèles locaux compatibles.

[![Ouvrir dans le Marketplace Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Estcool9&repository=SpaLink&category=integration)

[English](README.md) · **Français** · [Versions](https://github.com/Estcool9/SpaLink/releases) · [Signaler un problème](https://github.com/Estcool9/SpaLink/issues)

## Fonctionnalités

| Commandes | Diagnostic |
| --- | --- |
| Thermostat : température actuelle, consigne et chauffage | Connexion et transport |
| Alimentation, filtration et Hydrojet | Latence et dernière synchronisation |
| Bulles : Arrêt / Moyen / Fort | Code d'erreur, actualisation et export diagnostic |

- Un appareil par spa, identifiants stables, traductions françaises et anglaises.
- Découverte locale sans compte ou saisie de l’adresse IP pour le Hydrojet Pro validé.
- LAN prioritaire, vérification de l’identité à chaque lecture et commande, reconnexion automatique et confirmation des commandes. Aucun rejeu automatique d'une écriture incertaine.
- Fréquence d'actualisation réglable et secours cloud en lecture seule facultatif.

## Compatibilité

| Connexion | Prise en charge |
| --- | --- |
| LAN local (Gizwits) | Sans compte ; expérimental, validé sur un contrôleur Hydrojet Pro |
| Compte Bestway Connect | Cloud V01/V02 ; fonctionnalités variables selon le modèle |
| Ancienne méthode visiteur | Conservée pour les installations existantes |

Home Assistant **2026.11 ou supérieur**. Le spa doit déjà être connecté au Wi-Fi. Seule la configuration cloud nécessite un compte Bestway Connect. Les sécurités du fabricant restent indispensables.

## Installation

1. Ouvrez **Paramètres → Marketplace → Ajouter depuis un lien** et saisissez `https://github.com/Estcool9/SpaLink`. Installez la dernière version stable.
2. Ouvrez **Paramètres → Appareils et services → Ajouter une intégration → SpaLink for Bestway**.
3. Choisissez **Réseau local (sans compte Bestway)** pour un Hydrojet Pro compatible, ou le compte Bestway Connect pour les modèles cloud.
4. Découvrez le spa ou saisissez son adresse IPv4 privée, puis confirmez l’appareil détecté.

Avec HACS, ajoutez la même URL comme dépôt personnalisé de type Intégration. Le référencement dans le catalogue par défaut est en attente.

## Réglages

Dans **Configurer**, choisissez la fréquence d'actualisation (15 à 120 s en LAN ; 30 à 120 s en cloud) et les options de connexion. Par défaut : 30 s en LAN, 60 s en cloud. En cas de panne LAN, le secours cloud facultatif est en lecture seule : les commandes restent indisponibles jusqu'à la reconnexion locale. Le mode sans compte ne crée aucune session cloud. Une configuration compatible existante peut passer au local via **Reconfigurer** : les identifiants des entités sont conservés, mais les identifiants cloud sont retirés de la configuration active après confirmation. La latence mesure une requête complète, pas un ping. Actualiser le spa demande uniquement une lecture. Une commande locale dont l’état est déjà confirmé n’est pas renvoyée.

## Développement

[Feuille de route](ROADMAP.md) · [Contribuer](CONTRIBUTING.md) · [Consignes pour les agents](AGENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [Préparation HACS / Core](docs/SUBMISSION_READINESS.md)

## Aide

- [Dépannage et migration](docs/USER_GUIDE.md#français)
- [Notes sur le protocole LAN](docs/HYDROJET_PRO_LAN.md)
- [Historique des versions](CHANGELOG.md)

Projet communautaire indépendant, non affilié à Bestway ni à Home Assistant. Licence MIT. Basé sur [New_bestway_spa](https://github.com/M1R4G376/New_bestway_spa), avec les travaux de [cdpuk/ha-bestway](https://github.com/cdpuk/ha-bestway) et [jimsawinner/ha-bestway](https://github.com/jimsawinner/ha-bestway).
