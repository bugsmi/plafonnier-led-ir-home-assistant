# Remplacer la télécommande IR d'un plafonnier LED RGB à haut-parleur par Home Assistant

**But :** piloter depuis **Home Assistant** un plafonnier LED RGB avec haut-parleur Bluetooth, commandé
d'origine par une télécommande infrarouge générique à 12 touches (vendue aussi comme « télécommande de rechange
universelle pour plafonnier LED RVB intelligent »). Les 12 touches ont été **apprises, décodées et vérifiées** :
elles utilisent le protocole **NEC**, adresse `0x00 0xFF`. Un émetteur IR Tuya permet ensuite de tout commander
depuis Home Assistant (scripts et carte de tableau de bord).

Retour d'expérience — décembre 2026. Un seul émetteur IR peut commander **plusieurs plafonniers identiques**
dans son champ (ici sauna et buanderie).

![Télécommande](telecommande.jpg)

## Matériel

- Plafonnier LED RGB avec haut-parleur Bluetooth et cette télécommande IR
  (touches : Marche/Arrêt rouge, B−/B+, VOL+/VOL−, ⏮ ⏯ ⏭, RGB, WARM, COOL, MODE).
- Un émetteur IR Zigbee Tuya (type **ZS06** / UFO-R11) dans **Zigbee2MQTT**. Tout émetteur qui accepte
  un code Tuya (base64) convient ; les codes NEC sont aussi utilisables avec Broadlink, ESPHome, etc.

## Les codes

Protocole NEC : en-tête 9 ms / 4,5 ms, 32 bits envoyés poids faible d'abord =
adresse `0x00`, `0xFF`, commande, commande inversée.

| Touche | Commande NEC | Script Home Assistant |
|---|---|---|
| ⏻ Marche / Arrêt | `0x46` | `script.plafonnier_power` |
| B+ (luminosité +) | `0x47` | `script.plafonnier_luminosite_plus` |
| B− (luminosité −) | `0x45` | `script.plafonnier_luminosite_moins` |
| VOL+ | `0x40` | `script.plafonnier_vol_plus` |
| VOL− | `0x19` | `script.plafonnier_vol_moins` |
| ⏮ Piste précédente | `0x07` | `script.plafonnier_precedent` |
| ⏯ Lecture / Pause | `0x15` | `script.plafonnier_lecture` |
| ⏭ Piste suivante | `0x09` | `script.plafonnier_suivant` |
| RGB | `0x53` | `script.plafonnier_rgb` |
| WARM (blanc chaud) | `0x0C` | `script.plafonnier_warm` |
| COOL (blanc froid) | `0x5E` | `script.plafonnier_cool` |
| MODE | `0x18` | `script.plafonnier_mode` |

Avec un ESPHome ou un Broadlink : `address: 0xFF00` (ordre little-endian) et la commande ci-dessus,
ou directement les octets `00 FF <cmd> <~cmd>`.

## Générer le code Tuya d'une touche

Le script Python 3 `nec_tuya.py` (sans dépendance) fabrique le code base64 Tuya de n'importe quelle touche,
ce qui évite de les apprendre une par une :

```
python3 nec_tuya.py list            # les 12 touches avec leur code Tuya
python3 nec_tuya.py gen power       # code Tuya de la touche Marche/Arrêt
python3 nec_tuya.py gen 0x47        # code Tuya d'une commande NEC
python3 nec_tuya.py decode <code>   # adresse et commande d'un code appris
```

> Les scripts de mon installation utilisent les codes **appris** ; les codes générés suivent exactement
> le même protocole NEC (même adresse et même commande), mais je ne les ai pas testés un par un.

## Intégration Home Assistant

### Envoyer un code

Avec Zigbee2MQTT, l'émetteur reçoit le code par MQTT. Le topic peut utiliser le nom de l'émetteur
ou son adresse IEEE :

```yaml
action: mqtt.publish
data:
  topic: zigbee2mqtt/<nom_ou_adresse_IEEE_de_l_emetteur>/set
  payload: '{"ir_code_to_send": "<code Tuya>"}'
```

### Un script par touche

```yaml
alias: Plafonnier - Marche/Arrêt
description: Code IR Marche/Arrêt (NEC 00FF, commande 0x46)
icon: mdi:power
mode: single
sequence:
  - action: mqtt.publish
    data:
      topic: zigbee2mqtt/<emetteur>/set
      payload: '{"ir_code_to_send": "<code de python3 nec_tuya.py gen power>"}'
```

Faire de même pour les 11 autres touches (icônes : `mdi:brightness-7`, `mdi:brightness-5`,
`mdi:volume-plus`, `mdi:volume-minus`, `mdi:skip-previous`, `mdi:play-pause`, `mdi:skip-next`,
`mdi:palette`, `mdi:white-balance-incandescent`, `mdi:white-balance-sunny`, `mdi:swap-horizontal`).

### La carte du tableau de bord

```yaml
type: entities
title: Plafonnier
entities:
  - entity: script.plafonnier_power
    name: Marche/Arrêt
  - entity: script.plafonnier_luminosite_plus
    name: Luminosité +
  - entity: script.plafonnier_luminosite_moins
    name: Luminosité -
  - entity: script.plafonnier_vol_plus
    name: Volume +
  - entity: script.plafonnier_vol_moins
    name: Volume -
  - entity: script.plafonnier_precedent
    name: Piste précédente
  - entity: script.plafonnier_lecture
    name: Lecture/Pause
  - entity: script.plafonnier_suivant
    name: Piste suivante
  - entity: script.plafonnier_rgb
    name: RGB
  - entity: script.plafonnier_warm
    name: Blanc chaud
  - entity: script.plafonnier_cool
    name: Blanc froid
  - entity: script.plafonnier_mode
    name: Mode
```

## Apprendre / vérifier une touche avec un ZS06

1. Dans Home Assistant, appuyer sur le bouton **« Learn ir code »** de l'émetteur.
2. Appuyer une fois, brièvement, sur la touche de la télécommande, face à l'émetteur.
3. Le code apparaît dans le capteur **« Learned ir code »** ; le vérifier avec `python3 nec_tuya.py decode <code>`.

## Piège rencontré

Une touche mal apprise ne se voit pas : le code est valide, mais c'est celui d'une autre touche
(ici, « Marche/Arrêt » envoyait le code de MODE). Décoder chaque code appris et vérifier que toutes
les commandes sont différentes.
