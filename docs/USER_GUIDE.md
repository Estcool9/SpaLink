# SpaLink — User guide / Guide utilisateur

## English

- **Removal:** review and disable automations that control the spa; remove the SpaLink config entry in Settings > Devices & services, then uninstall SpaLink from HACS/Marketplace (or remove only its custom integration folder after backing up and stopping Home Assistant for manual installations). Restart Home Assistant. This removes HA control, not the spa Wi-Fi configuration or Bestway account. Review any remaining dashboard references. Do not delete the entry if you only want to change connection mode.

- **Account-free setup:** choose Local network in the integration setup. Discovery uses Home Assistant’s enabled IPv4 adapters. If broadcast cannot cross a router or VLAN, enter the spa’s private IPv4 address. The spa must already be on Wi-Fi; Wi-Fi provisioning is not implemented. Only a discovered supported Hydrojet Pro is accepted. A local status read validates the setup.
- **Convert an existing compatible entry:** back up Home Assistant, select Reconfigure from the entry menu, verify the same spa is found, and explicitly confirm LAN-only mode. This removes account credentials from the active entry and preserves entity IDs. It does not erase older backups. Returning to cloud requires account setup again. Do not create two entries for the same spa.

- **Changed IP address:** SpaLink checks identity on each LAN request and rediscovers the same spa. Use Reconfigure to enter a new private address if broadcasts cannot reach it.
- **Refresh spa status:** requests a fresh read without starting a motor or changing a temperature. Repeated refresh requests are coalesced by Home Assistant.
- **No spa in the account:** verify the spa is visible in Bestway Connect and the region is correct; share it with the same account if needed.
- **LAN unavailable:** verify Wi-Fi and network reachability between Home Assistant and the spa; UDP 12414 discovery and TCP 12416 access are required. The integration retries; it never sends cloud commands while LAN mode is selected.
- **Cloud read-only:** the status may be stale; do not rely on it for physical safety decisions. To avoid any cloud fallback after initial account setup, disable it in Configure.
- **Command not confirmed:** check the physical display. A failed confirmation does not guarantee that the command was not applied. Controls are temporarily unavailable after an uncertain local write until a fresh read succeeds. Avoid blindly repeating it.
- **Diagnostics:** use Download diagnostics from the integration menu. Review the export before attaching it to an issue. Do not share credentials, private network details or raw packets.
- **Migration from New Bestway Spa:** back up Home Assistant, disable the old integration entry, configure SpaLink separately and update automations/dashboard references. Do not run both against one spa. Roll back by disabling SpaLink and re-enabling the old entry.
- **Upgrade from 0.1.0 or earlier:** use `off`, `medium`, `high` for the bubbles selector instead of `Off`, `L1`, `L2`. Other surviving IDs are preserved. The thermostat contains current temperature, setpoint and heating; duplicate entities and maintenance reminders have been removed.
- **Limitations:** the local protocol is experimental and model-gated. Cloud status can lag; not every spa supports every control. Firmware updates and fault resets are not implemented. Check the spa display and manual for faults.

## Français

- **Désinstallation :** vérifiez et désactivez les automatisations qui pilotent le spa, supprimez la configuration SpaLink dans Paramètres > Appareils et services, puis désinstallez SpaLink depuis HACS/Marketplace (ou retirez uniquement son dossier d’intégration après sauvegarde et arrêt de Home Assistant pour une installation manuelle). Redémarrez Home Assistant et vérifiez les références restantes dans les tableaux de bord. Cela retire le contrôle HA, pas le Wi-Fi ni le compte Bestway. Pour changer le mode de connexion, utilisez Reconfigurer plutôt que de supprimer l’entrée.

- **Configuration sans compte :** choisissez Réseau local dans l’assistant de configuration. La découverte utilise les interfaces IPv4 activées dans Home Assistant. Si un routeur ou VLAN bloque les diffusions, saisissez l’adresse IPv4 privée du spa. Il doit déjà être connecté au Wi-Fi ; la configuration Wi-Fi du spa lui-même n’est pas implémentée. Seul un Hydrojet Pro compatible détecté est accepté, après lecture de validation.
- **Convertir une configuration existante :** sauvegardez Home Assistant, choisissez Reconfigurer dans le menu de l’intégration, vérifiez que le même spa est retrouvé et confirmez le mode exclusivement local. Les identifiants cloud sont retirés de la configuration active et les entités conservées. Les anciennes sauvegardes ne sont pas effacées. Le retour au cloud nécessite une nouvelle configuration de compte. Ne créez pas deux configurations pour le même spa.

- **Adresse IP modifiée :** SpaLink vérifie l’identité à chaque requête LAN et retrouve le même spa. Utilisez Reconfigurer pour saisir la nouvelle adresse privée si les diffusions ne passent pas.
- **Actualiser le spa :** demande une lecture sans démarrer de moteur ni modifier la température. Home Assistant regroupe les demandes répétées.
- **Spa absent du compte :** vérifiez sa présence dans Bestway Connect et la région. Partagez-le avec le même compte si nécessaire.
- **LAN indisponible :** vérifiez le Wi-Fi et l'accès réseau entre Home Assistant et le spa (découverte UDP 12414 et accès TCP 12416). SpaLink réessaie sans envoyer de commandes cloud en mode LAN.
- **Cloud en lecture seule :** les valeurs peuvent être anciennes. Ne les utilisez pas pour prendre une décision de sécurité. Désactivez le secours cloud dans Configurer pour un fonctionnement exclusivement local après la configuration initiale.
- **Commande non confirmée :** consultez l'afficheur du spa. Une confirmation manquante ne prouve pas que la commande n'a pas été appliquée. Les commandes restent temporairement indisponibles après une écriture locale incertaine, jusqu’à une nouvelle lecture réussie. Évitez les répétitions à l'aveugle.
- **Diagnostic :** téléchargez le diagnostic depuis le menu de l'intégration. Vérifiez le contenu avant de le joindre à un ticket. Ne partagez jamais vos identifiants, détails réseau privés ou captures brutes.
- **Migration depuis New Bestway Spa :** sauvegardez Home Assistant, désactivez l'ancienne intégration, configurez SpaLink et mettez à jour les références des tableaux de bord et automatisations. Ne pilotez pas un même spa avec les deux intégrations. Pour revenir en arrière, désactivez SpaLink puis réactivez l'ancienne intégration.
- **Mise à jour depuis 0.1.0 ou antérieur :** utilisez `off`, `medium`, `high` au lieu de `Off`, `L1`, `L2` pour les bulles. Les autres identifiants conservés restent identiques. Le thermostat réunit température, consigne et chauffage ; les doublons et rappels ont été retirés.
- **Limites :** LAN expérimental et limité au modèle validé. Le cloud peut être en retard et chaque spa possède des fonctionnalités différentes. Mise à jour firmware et réinitialisation des défauts non disponibles. Consultez le manuel et l'afficheur en cas d'erreur.
