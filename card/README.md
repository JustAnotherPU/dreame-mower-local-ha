# mower-glass-card

A Lovelace card for a Dreame robot mower (A1 Pro) run by this add-on. The garden map takes most of the card: lawn
zones with their names and areas, no-go zones, paths, the dock, and the mower live with its heading and the trail it
cut. Tap zones to mow only those. Status, battery, task progress and the controls sit in a bar; settings, schedule,
history and care are in a side panel (tabs on a phone). The text is in French or English. The card is a single
JavaScript file with no build step and no dependencies.

Version 0.5.3.16.

## Install

1. Copy `mower-glass-card.js` and the `media/` folder from this folder to `/config/www/mower-glass/`, so that you
   have `/config/www/mower-glass/mower-glass-card.js` and `/config/www/mower-glass/media/`. The card loads its
   textures from `media/` next to the JavaScript file.
2. Settings > Dashboards > Resources > Add resource: URL `/local/mower-glass/mower-glass-card.js?v=0.5.3.16`, type
   JavaScript module. Change the `?v=` part when you update the file, so browsers fetch the new one.
3. Add a card with the YAML from `config.example.yaml`, with your own garden (below). It works best alone in a
   panel view.

The browser console shows `MOWER-GLASS-CARD 0.5.3.16` when the card has loaded.

The layout follows the card's size: a phone shows one tab at a time, a tablet shows three columns over a bar, and a
foldable's open screen held sideways (such as an iPhone Duo) gets its own arrangement.

## Garden

The card does not read the map from the mower by itself. Save what the add-on's `GET /api/garden` returns (in the
add-on panel, or `/api/garden` through ingress) as `garden.json`, then turn it into a card block with the add-on's
tool:

    python3 tools/garden_card.py garden.json

It prints a YAML block that starts with `garden:`. Put that block in the card config in place of the example's
`garden:` line.

Everything is in one frame, in millimetres, with y pointing up. In `dock`, `a` is the heading in degrees,
counter-clockwise from the +x axis. Empty lists are fine. If a zone has no `area_m2`, the card computes it from the
polygon. Run the tool again when you change the map in the Dreame app.

The Edges and Spot modes of quick mow need the mower's edges and spot areas. With add-on 0.6.7 or later the card
reads them from the add-on's Map items sensor, so there is nothing to add. It takes the no-go areas and zone names
from that sensor too, in place of the ones in `garden:` (if both carry a `map_id`, only when they match). With an
older add-on, add two keys under `garden:` by hand; the tool does not print them:

    edges: [[1, 0], [2, 0]]               # [zone id, contour index] pairs, sent as they are to mow_edges
    spots: [{id: 1, name: "Spot 1"}]      # the add-on's spot area ids, with a name for the card

Without edges or spots, those two modes stay greyed out and say why when tapped. The add-on marks edge and spot
mowing as not yet tried on a real mower.

`garden_url` is optional: a URL the browser can read that returns the add-on's `/api/garden`. The card then polls it
for the whole trail, obstacles and per-zone status. The request is sent with same-origin credentials only. The
add-on serves `/api/garden` on 127.0.0.1 and through Home Assistant's ingress only (see
[addon/README.md](../addon/README.md)), so there is no plain LAN address for it. Without `garden_url` the trail
comes from the position sensor.

## Config

| key | default | |
|---|---|---|
| `garden` | required | the block printed by `tools/garden_card.py` |
| `entity_prefix` | `dreame_a1_pro` | entities are `<domain>.<prefix>_<suffix>` |
| `entities` | | override single entities, for example `{battery: sensor.x, mower: lawn_mower.y, rain_protection: switch.z}` |
| `language` | Home Assistant's | `fr` or `en` |
| `theme` | `auto` | `auto` follows Home Assistant's dark mode; or `day` / `evening` |
| `height` | | CSS height of the card, for example `800px` |
| `weather` | the first `weather.*` | weather entity for the mow-ready verdict and forecast |
| `garden_url` | | see above |
| `hero_image` | bundled picture | your mower on its station, transparent PNG, drawn at its own aspect ratio |
| `map_robot_image` | bundled sprite | the mower seen from above, nose up; the map turns it to the heading |
| `underside_image` | none | the mower's underside, shown in the Care tab |
| `hero_parts` | shapes for the bundled picture | the parts of `hero_image` as polygons in percent: `{stop, lid, nose, shell, skirt, brush}`, each `[[x, y], ...]`; `null` hides one |
| `hero_ground` | `[50, 90, 50, 14]` | the shadow ellipse under the mower: centre x, centre y, radius x, radius y, in percent of `hero_image` |
| `underside_labels` | `{blades: [50, 55], wheels: [21, 80]}` | blade disc and wheels on `underside_image`, in percent |
| `blade_count` | `3` | shown with the blades in Care |
| `map3d` | none | the vendor app's 3D map as a binary PCD point cloud; adds a 3D view on the map. Give it as `media-source://media_source/local/...` to keep it behind Home Assistant's login. Home Assistant only serves image, audio and video types from `/media`, so give the file an image extension, for example `map3d.pcd.png` |

`hero_station_image`, `hero_style` and `hero_glows` are still accepted and ignored.

Your own pictures can live in `/media` and be given as `media-source://media_source/local/...`, which stays behind
Home Assistant's login. Files under `/config/www` (`/local/...`) are served without login.

## Entities and commands

The card reads the entities this add-on creates, `<domain>.dreame_a1_pro_<name>` by default. Any entity can be
missing: its part of the card hides or shows a dash. A setting is writable when its entity is a `switch`, `select` or
`number`.

Mow, pause and dock use the `lawn_mower` services. Zone, edge and spot mowing, Stop and Find go through
`mqtt.publish` to `mower_local/command`. Every start asks for confirmation first. Stop warns that the mower then stays
locked until its PIN is entered on it. The controls follow the mower's `supported_features`: with the add-on's
commands switched off, they show as disabled.


## Pictures

The pictures in `media/` are not covered by this repository's MIT licence. Dreame and A1 Pro are trademarks of Dreame; this project is not affiliated with Dreame.
