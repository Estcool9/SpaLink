# SpaLink — User guide / Guide utilisateur

## English

- **No spa in the account:** verify the spa is visible in Bestway Connect and the region is correct; share it with the same account if needed.
- **LAN unavailable:** verify Wi-Fi and network reachability between Home Assistant and the spa; UDP 12414 discovery and TCP 12416 access are required. The integration retries; it never sends cloud commands while LAN mode is selected.
- **Cloud read-only:** the status may be stale; do not rely on it for physical safety decisions. To avoid any cloud fallback after initial account setup, disable it in Configure.
- **Command not confirmed:** check the physical display. A failed confirmation does not guarantee that the command was not applied. Avoid blindly repeating it.
- **Diagnostics:** use Download diagnostics from the integration menu. Review the export before attaching it to an issue. Do not share credentials, private network details or raw packets.
- **Migration from New Bestway Spa:** back up Home Assistant, disable the old integration entry, configure SpaLink separately and update automations/dashboard references. Do not run both against one spa. Roll back by disabling SpaLink and re-enabling the old entry.
- **Upgrade from 0.1.0 or earlier:** use `off`, `medium`, `high` for the bubbles selector instead of `Off`, `L1`, `L2`. Other surviving IDs are preserved. The thermostat contains current temperature, setpoint and heating; duplicate entities and maintenance reminders have been removed.
- **Limitations:** the local protocol is experimental and model-gated. Cloud status can lag; not every spa supports every control. Firmware updates and fault resets are not implemented. Check the spa display and manual for faults.

## Français

- **Spa absent du compte :** vérifiez sa présence dans Bestway Connect et la région. Partagez-le avec le même compte si nécessaire.
- **LAN indisponible :** vérifiez le Wi-Fi et l'accès réseau entre Home Assistant et le spa (découverte UDP 12414 et accès TCP 12416). SpaLink réessaie sans envoyer de commandes cloud en mode LAN.
- **Cloud en lecture seule :** les valeurs peuvent être anciennes. Ne les utilisez pas pour prendre une décision de sécurité. Désactivez le secours cloud dans Configurer pour un fonctionnement exclusivement local après la configuration initiale.
- **Commande non confirmée :** consultez l'afficheur du spa. Une confirmation manquante ne prouve pas que la commande n'a pas été appliquée. Évitez les répétitions à l'aveugle.
- **Diagnostic :** téléchargez le diagnostic depuis le menu de l'intégration. Vérifiez le contenu avant de le joindre à un ticket. Ne partagez jamais vos identifiants, détails réseau privés ou captures brutes.
- **Migration depuis New Bestway Spa :** sauvegardez Home Assistant, désactivez l'ancienne intégration, configurez SpaLink et mettez à jour les références des tableaux de bord et automatisations. Ne pilotez pas un même spa avec les deux intégrations. Pour revenir en arrière, désactivez SpaLink puis réactivez l'ancienne intégration.
- **Mise à jour depuis 0.1.0 ou antérieur :** utilisez `off`, `medium`, `high` au lieu de `Off`, `L1`, `L2` pour les bulles. Les autres identifiants conservés restent identiques. Le thermostat réunit température, consigne et chauffage ; les doublons et rappels ont été retirés.
- **Limites :** LAN expérimental et limité au modèle validé. Le cloud peut être en retard et chaque spa possède des fonctionnalités différentes. Mise à jour firmware et réinitialisation des défauts non disponibles. Consultez le manuel et l'afficheur en cas d'erreur.
