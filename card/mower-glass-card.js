// mower-glass-card: Home Assistant card for a Dreame robot mower (mower_local add-on). One file, no dependency.
const VERSION = "0.5.3.16";

// ---------- photo textures (generated, in media/ next to this file); the card waits up to 4 s, then draws with what it has ----------
const IMG = {};
const IMG_READY = Promise.all(["grass.jpg", "grass-long.jpg", "hedge.jpg", "gravel.jpg", "mulch.jpg", "flowers.jpg", "stone.jpg", "tree.png", "mower-v2.png", "hero.png"].map((n) => new Promise((res) => {
  const i = new Image(); i.onload = () => { IMG[n.split(".")[0]] = i; res(); }; i.onerror = () => res(); i.src = new URL(`./media/${n}`, import.meta.url).href;
})));
await Promise.race([IMG_READY, new Promise((r) => setTimeout(r, 4000))]);

// ---------- strings: one table per language, same keys (the harness checks it) ----------
const T = {
  en: {
    mower: "Lawn mower", eye: "Mower", s_mowing: "Mowing", s_docked: "Docked", s_charging: "Charging", s_returning: "Returning", s_paused: "Paused", s_error: "Error", s_offline: "Offline", s_idle: "Idle",
    sub_offline: "The mower is not reachable", sub_ready: "Ready", sub_charging: "Charging on the dock", sub_back: "Going back to the dock", sub_idle: "Stopped on the lawn",
    left: "{n} min left", mowed: "{n} m² mowed", err_code: "Error code {c}", err_check: "Check the mower",
    start: "Mow", whole: "Whole garden", pause: "Pause", resume: "Resume", stop: "Stop", dock: "Send to dock", zones_n: "{n} zones", zone_1: "1 zone",
    mow_zones: "Mow", clear: "Clear selection", cmd_off: "Commands are off in the add-on", cmd_off_s: "Commands off in the add-on", cmd_part: "Some commands are off in the add-on",
    hint: "Tap zones to mow only those", garden_sum: "{z} · {a} m²", setup: "Add the garden to the card config.", setup2: "Run tools/garden_card.py in the add-on and paste what it prints under garden:",
    dlg_whole: "Mow the whole garden?", dlg_zones: "Mow {z}?", dlg_resume: "Resume mowing?", dlg_q: "Lawn clear of toys, hoses and pets?", cancel: "Cancel",
    tab_garden: "Garden", tab_settings: "Settings", tab_schedule: "Schedule", tab_care: "Care",
    rain: "Rain protection", dnd: "Do not disturb", frost: "Frost protection", height: "Cutting height", mode: "Mowing mode", ro: "Read only", on: "On", off: "Off",
    lower: "Lower", higher: "Higher", no_set_t: "No settings yet", no_set: "The add-on has not published any mower settings.", firmware: "Firmware {v}",
    sch_empty_t: "No schedule", sch_empty: "Schedules saved on the mower show here.", sch_off: "Off", every_day: "Every day", sch_name: "Schedule {n}",
    d_mon: "Mon", d_tue: "Tue", d_wed: "Wed", d_thu: "Thu", d_fri: "Fri", d_sat: "Sat", d_sun: "Sun",
    parts: "Parts", parts_s: "Remaining life", blades: "Blades", blades_n: "{n} blades", brush_s: "Brush", lift_s: "Lift alarm", child_s: "Child lock", wheels: "Wheels · check", brush: "Cleaning brush", maint: "Robot check", runs: "Recent runs", runs_s: "Newest first",
    task: "Task", battery: "Battery", garden: "Garden", map_aria: "Garden map: tap lawn zones to select them", panels: "Panels", controls: "Mower controls", selected: "selected",
    m_standard: "Standard", m_efficient: "Efficient", m_edge: "Edges", m_quiet: "Quiet", m_careful: "Careful",
    al_cold: "Charging paused: battery too cold", al_low: "Battery low", al_drop: "Battery dropping fast", al_away: "Offline away from the station", al_maint: "Maintenance due", alerts: "Alerts",
    wifi: "Wi-Fi {n} dBm", rain_hold: "Rain pause until {t}", quiet: "Quiet hours until {t}", next_run: "Next run {d} {t}", frost_on: "Frost protection on",
    w_clear: "Clear", w_cloudy: "Cloudy", w_fog: "Fog", w_hail: "Hail", w_storm: "Storm", w_partly: "Partly cloudy", w_pouring: "Heavy rain", w_rainy: "Rain", w_snowy: "Snow", w_sleet: "Sleet", w_sunny: "Sunny", w_windy: "Windy", w_odd: "Unusual weather",
    heading: "Heading", zone: "Zone", signal: "Wi-Fi", pattern: "Pattern", dir_fixed: "Straight lines", "dir_criss-cross": "Criss-cross", dir_chequerboard: "Chequerboard", status: "Status", position_src: "Position",
    obstacle: "Obstacle", obs_size: "Size", obs_type: "Kind", obs_kind: "Type {n}", obs_met: "Met while mowing", obs_where: "Where",
    area: "Area", progress: "Progress", last_mowed: "Last mowed", never: "Not yet", z_done: "Done", z_queued: "Waiting", z_mowing: "Mowing now", z_paused: "Paused", z_idle: "Not in a task",
    details: "Details", close: "Close", mow_this: "Mow this zone",
    life: "Lifetime", life_s: "All tasks so far", tot_area: "Mowed", tot_time: "Mowing time", tot_tasks: "Tasks",
    replay: "Last run", this_run: "This run", play: "Replay the run", pause_replay: "Stop the replay", scrub: "Run timeline", minutes: "{n} min",
    zin: "Zoom in", zout: "Zoom out", zfit: "Show the whole garden", wmap: "Wi-Fi coverage", w_weak: "Weak", w_strong: "Strong", m3d: "3D map", m3x: "Close the 3D map", m3d_hint: "Drag to turn, pinch or scroll to zoom", m3d_load: "Loading the 3D map", m3d_err: "The 3D map could not be loaded", m3d_gl: "This browser cannot draw the 3D map",
    r_all_area: "Whole garden", r_edges: "Edges", r_zones: "Zones", r_spot: "Spot", r_patrol: "Patrol", r_unfinished: "Not finished", r_interrupted: "Interrupted",
    cold: "Too cold to charge", s_charging_paused: "Charging paused", robot_sheet: "Mower details",
    tab_map: "Map", find: "Find mower", rain_go: "Mow despite rain", edge_c: "Edge mowing", recharge: "Recharge at {a} %, resume at {b} %",
    lidar: "LiDAR avoidance", lock_s: "Lift alarm · Child lock", rain_s: "Rain sensor", rain_hold_s: "Rain pause", rain_holding: "Waiting", until: "Until {t}", cold_s: "Too cold",
    dlg_stop: "Stop the mower?", dlg_stop_p: "The task ends here. The mower then stays locked until you enter its PIN on the mower.",
    rd_title: "Mow-ready", rd_ok_until: "Good to mow until {t}", rd_ok: "Good to mow", rd_rain_at: "Rain expected at {t}", rd_raining: "Raining now", rd_cold: "Too cold (frost protection on)",
    rd_dry: "Dry ground", rd_wet: "Wet ground", rd_g_dry: "Rain sensor dry, no rain pause", rd_g_wet: "The rain sensor reports rain", rd_g_off: "Rain protection off: the mower ignores rain",
    rd_t_frost: "Frost protection on: the mower stays docked below {n} °C", rd_frost_off: "Frost protection off", rd_t_none: "No temperature from the weather entity",
    rd_f_rain: "Rain {t}", rd_f_dry: "Dry {n} h", rd_f_none: "No forecast", rd_fd_rain: "Rain from {t}, {p} % chance", rd_fd_dry: "No rain in the next {n} hours", rd_fd_none: "The weather entity has no hourly forecast", rd_quiet: "Quiet hours from {t}",
    wk_title: "This week", next_lbl: "Next run", lr_last: "Last run", lr_next: "Next run", no_runs: "No run yet", no_plan: "None planned", wk_empty: "No run in the last 7 days", wk_old: "Only the last run's path is kept", wk_day: "{d}: {a} m², replay on the map", wk_none: "{d}: no run", wk_busy: "The replay waits until the mower is back",
    q_title: "Quick mow", q_mow: "Mow {z}", q_mow_all: "Mow all zones", h_left_s: "~{n} h left", blades_x: "Blades ×{n}", layers: "Map layers", l_path: "Mowed path", l_wifi: "Wi-Fi coverage", l_nogo: "No-go zones", l_3d: "3D view", zp_tap: "tap one to mow it", q_mow_edge: "Mow {z} edges", zm_zones: "Zones", zm_edges: "Edges", zm_spots: "Spot", zp_hint: "Tap a zone or use the arrow keys to pick", zp_sub_never: "Not mowed yet", dlg_edges: "Mow the edges?", dlg_spots: "Mow the spot areas?", q_no_edges: "No edge list in the garden config", q_no_spots: "No spot area in the garden config",
    go_care: "Open Care", h_used: "{a} of {b} h used", show_on: "{p}: show on the photo", go_set: "Open Settings", h_left: "About {n} h left", sig_good: "Good signal", sig_fair: "Fair signal", sig_weak: "Weak signal",
    pins: "Show the parts on the mower", dlg_rain: "Mow despite the rain?", dlg_rain_p: "The rain pause ends and the mower starts mowing.", hero: "The mower and its station", actions: "Mower actions", out_on: "Out on the lawn",
    tab_mow: "Mow", tab_history: "History", live: "Live", all_zones: "All zones", opts: "Options", opts_n: "{n} on", c_mowed: "Mowed", c_today: "Mowed today", c_of: "of {a} m²", lights: "Lights", charged: "charged", h_short: "~{n} h", unknown_l: "unknown",
    ring_mowed: "mowed", ring_back: "back around {t}", wk7_title: "Last 7 days", runs_n: "{n} runs", run_1: "1 run", hm: "{h} h {m}", device: "Device", grp_beh: "Behaviour", grp_safe: "Safety", grp_robot: "Robot",
    recharge_at: "Recharge at", resume_at: "Resume at", z_tap: "tap one to mow it", fw_s: "Firmware",
    x_rain_delay: "Wait after rain", x_dnd_win: "Quiet hours", x_dirmode: "Mowing pattern", x_angle: "Mowing angle", x_turning: "Turning", x_slow: "Slow at night", x_slow_win: "Slow hours", x_obs_h: "Lowest obstacle avoided", x_obs_d: "Distance to obstacles", x_edge_av: "Avoid obstacles on edges", x_path_av: "Avoid obstacles on paths",
    x_safe_edge: "Safe edge mowing", x_bp: "Continue where it stopped", x_nav: "Way between zones", x_idle_home: "Return to the station when idle", x_chg: "Charge only in set hours", x_chg_win: "Charging hours", x_lights: "Lights", x_volume: "Volume", x_v_reg: "Regular prompts", x_v_work: "Work status prompts", x_v_special: "Special status prompts", x_v_err: "Error prompts", x_voice_lang: "Voice language", x_text_lang: "Text language",
    grp_snd: "Sound and language", grp_map: "Map", grp_act: "Actions", m_direct: "Direct", m_varied: "Varied", "m_lawn care": "Lawn care", from: "from", to: "to",
    ac_clear: "Clear the error", ac_stopret: "Stop the return", ac_sync: "Set the clock", ac_make3d: "Make a new 3D map", ac_clear_b: "Clear", ac_stopret_b: "Stop", ac_sync_b: "Set", ac_make3d_b: "Make", ask_3d: "Make a new 3D map?", ask_3d_p: "Tried once here: the mower accepted it, stayed on its station and made no new map.",
    mp_add: "Add to the map", mp_nogo: "No-go area", mp_wall: "No-go line", mp_spot: "Spot area", mp_point: "Maintenance point", mp_del: "Delete", mp_del_q: "Delete {z}?", mp_del_p: "It disappears from the mower's map.", mp_go: "Send", mp_go_q: "Send the mower to {z}?", mp_mow: "Mow", mp_off: "To change the map here, turn on map_edit in the add-on.", mp_hint: "Tap the map to place it", mp_lawn: "Place it on the lawn", mp_busy: "Not while the mower is working", mp_w: "Width", mp_l: "Length", mp_turn: "Turn", mp_save: "Save", mp_name: "Name of {z}",
    sc_add: "Add a run", sc_del: "Delete this run", sc_off: "To add or change runs here, turn on schedule_edit in the add-on.", sc_on_q: "Turn {z} on?", sc_on_p: "The mower then starts by itself at the planned times.", sc_turn: "Turn on", sc_days: "Days", sc_time: "Start", sc_nodays: "Pick at least one day", sc_two: "At most 2 runs a day, at different times", sc_del_q: "Delete this run?", sc_unread: "This plan can only be changed in the Dreame app.",
  },
  fr: {
    mower: "Tondeuse", eye: "Tondeuse", s_mowing: "Tonte", s_docked: "À la base", s_charging: "En charge", s_returning: "Retour", s_paused: "En pause", s_error: "Erreur", s_offline: "Hors ligne", s_idle: "À l'arrêt",
    sub_offline: "La tondeuse ne répond pas", sub_ready: "Prête", sub_charging: "Se recharge sur la base", sub_back: "Rentre à la base", sub_idle: "Arrêtée sur la pelouse",
    left: "reste {n} min", mowed: "{n} m² tondus", err_code: "Code d'erreur {c}", err_check: "Vérifiez la tondeuse",
    start: "Tondre", whole: "Tout le jardin", pause: "Pause", resume: "Reprendre", stop: "Arrêter", dock: "Renvoyer à la base", zones_n: "{n} zones", zone_1: "1 zone",
    mow_zones: "Tondre", clear: "Effacer la sélection", cmd_off: "Commandes désactivées dans l'add-on", cmd_off_s: "Commandes coupées dans l'add-on", cmd_part: "Certaines commandes sont désactivées dans l'add-on",
    hint: "Touchez des zones pour ne tondre qu'elles", garden_sum: "{z} · {a} m²", setup: "Ajoutez le jardin à la configuration de la carte.", setup2: "Lancez tools/garden_card.py dans l'add-on et collez ce qu'il affiche sous garden:",
    dlg_whole: "Tondre tout le jardin ?", dlg_zones: "Tondre {z} ?", dlg_resume: "Reprendre la tonte ?", dlg_q: "Pelouse libre de jouets, tuyaux et animaux ?", cancel: "Annuler",
    tab_garden: "Jardin", tab_settings: "Réglages", tab_schedule: "Planning", tab_care: "Entretien",
    rain: "Protection pluie", dnd: "Ne pas déranger", frost: "Protection gel", height: "Hauteur de coupe", mode: "Mode de tonte", ro: "Lecture seule", on: "Activé", off: "Désactivé",
    lower: "Plus bas", higher: "Plus haut", no_set_t: "Pas encore de réglages", no_set: "L'add-on n'a publié aucun réglage de la tondeuse.", firmware: "Micrologiciel {v}",
    sch_empty_t: "Aucun planning", sch_empty: "Les plannings enregistrés sur la tondeuse s'affichent ici.", sch_off: "Désactivé", every_day: "Tous les jours", sch_name: "Planning {n}",
    d_mon: "lun", d_tue: "mar", d_wed: "mer", d_thu: "jeu", d_fri: "ven", d_sat: "sam", d_sun: "dim",
    parts: "Pièces", parts_s: "Durée de vie restante", blades: "Lames", blades_n: "{n} lames", brush_s: "Brosse", lift_s: "Alarme levage", child_s: "Verrou enfant", wheels: "Roues · contrôle", brush: "Brosse de nettoyage", maint: "Contrôle robot", runs: "Dernières tontes", runs_s: "Les plus récentes d'abord",
    task: "Tâche", battery: "Batterie", garden: "Jardin", map_aria: "Plan du jardin : touchez les zones de pelouse pour les choisir", panels: "Panneaux", controls: "Commandes de la tondeuse", selected: "choisie",
    m_standard: "Standard", m_efficient: "Efficace", m_edge: "Bordures", m_quiet: "Silencieux", m_careful: "Prudent",
    al_cold: "Charge en pause : batterie trop froide", al_low: "Batterie faible", al_drop: "La batterie baisse vite", al_away: "Hors ligne loin de la base", al_maint: "Entretien à faire", alerts: "Alertes",
    wifi: "Wi-Fi {n} dBm", rain_hold: "Pause pluie jusqu'à {t}", quiet: "Heures calmes jusqu'à {t}", next_run: "Prochaine tonte {d} {t}", frost_on: "Protection gel activée",
    w_clear: "Ciel dégagé", w_cloudy: "Nuageux", w_fog: "Brouillard", w_hail: "Grêle", w_storm: "Orage", w_partly: "Éclaircies", w_pouring: "Forte pluie", w_rainy: "Pluie", w_snowy: "Neige", w_sleet: "Neige fondue", w_sunny: "Ensoleillé", w_windy: "Venteux", w_odd: "Météo inhabituelle",
    heading: "Cap", zone: "Zone", signal: "Wi-Fi", pattern: "Motif", dir_fixed: "Lignes droites", "dir_criss-cross": "Croisé", dir_chequerboard: "Damier", status: "État", position_src: "Position",
    obstacle: "Obstacle", obs_size: "Taille", obs_type: "Genre", obs_kind: "Type {n}", obs_met: "Rencontré pendant la tonte", obs_where: "Endroit",
    area: "Surface", progress: "Avancement", last_mowed: "Dernière tonte", never: "Pas encore", z_done: "Terminée", z_queued: "En attente", z_mowing: "En cours", z_paused: "En pause", z_idle: "Hors tâche",
    details: "Détails", close: "Fermer", mow_this: "Tondre cette zone",
    life: "Depuis le début", life_s: "Toutes les tâches", tot_area: "Tondu", tot_time: "Temps de tonte", tot_tasks: "Tâches",
    replay: "Dernière tonte", this_run: "Tonte en cours", play: "Rejouer la tonte", pause_replay: "Arrêter la lecture", scrub: "Chronologie de la tonte", minutes: "{n} min",
    zin: "Zoomer", zout: "Dézoomer", zfit: "Voir tout le jardin", wmap: "Couverture Wi-Fi", w_weak: "Faible", w_strong: "Fort", m3d: "Carte 3D", m3x: "Fermer la carte 3D", m3d_hint: "Glissez pour tourner, pincez ou faites défiler pour zoomer", m3d_load: "Chargement de la carte 3D", m3d_err: "La carte 3D n'a pas pu être chargée", m3d_gl: "Ce navigateur ne peut pas afficher la carte 3D",
    r_all_area: "Tout le jardin", r_edges: "Bordures", r_zones: "Zones", r_spot: "Zone ponctuelle", r_patrol: "Ronde", r_unfinished: "Pas terminée", r_interrupted: "Interrompue",
    cold: "Trop froide pour charger", s_charging_paused: "Charge en pause", robot_sheet: "Détails de la tondeuse",
    tab_map: "Carte", find: "Localiser", rain_go: "Tondre malgré la pluie", edge_c: "Tonte des bordures", recharge: "Recharge à {a} %, reprise à {b} %",
    lidar: "Évitement LiDAR", lock_s: "Alarme levage · Verrou enfant", rain_s: "Capteur de pluie", rain_hold_s: "Pause pluie", rain_holding: "En attente", until: "Jusqu'à {t}", cold_s: "Trop froide",
    dlg_stop: "Arrêter la tondeuse ?", dlg_stop_p: "La tâche s'arrête ici. La tondeuse reste ensuite verrouillée jusqu'à la saisie de son code PIN sur la tondeuse.",
    rd_title: "Prête à tondre", rd_ok_until: "Bon pour tondre jusqu'à {t}", rd_ok: "Bon pour tondre", rd_rain_at: "Pluie prévue à {t}", rd_raining: "Il pleut", rd_cold: "Trop froid (protection gel activée)",
    rd_dry: "Sol sec", rd_wet: "Sol mouillé", rd_g_dry: "Capteur de pluie sec, pas de pause pluie", rd_g_wet: "Le capteur de pluie signale de la pluie", rd_g_off: "Protection pluie désactivée : la tondeuse ignore la pluie",
    rd_t_frost: "Protection gel activée : la tondeuse reste à la base sous {n} °C", rd_frost_off: "Protection gel désactivée", rd_t_none: "Pas de température dans l'entité météo",
    rd_f_rain: "Pluie {t}", rd_f_dry: "Sec {n} h", rd_f_none: "Pas de prévisions", rd_fd_rain: "Pluie dès {t}, risque {p} %", rd_fd_dry: "Pas de pluie dans les {n} prochaines heures", rd_fd_none: "L'entité météo n'a pas de prévisions horaires", rd_quiet: "Heures calmes dès {t}",
    wk_title: "Cette semaine", next_lbl: "Prochaine tonte", lr_last: "Dernière", lr_next: "Prochaine", no_runs: "Pas encore de tonte", no_plan: "Aucune prévue", wk_empty: "Aucune tonte ces 7 derniers jours", wk_old: "Seul le trajet de la dernière tonte est gardé", wk_day: "{d} : {a} m², rejouer sur la carte", wk_none: "{d} : pas de tonte", wk_busy: "La lecture attend le retour de la tondeuse",
    q_title: "Tonte rapide", q_mow: "Tondre {z}", q_mow_all: "Tondre toutes les zones", h_left_s: "~{n} h restantes", blades_x: "Lames ×{n}", layers: "Calques de la carte", l_path: "Trajet tondu", l_wifi: "Couverture Wi-Fi", l_nogo: "Zones interdites", l_3d: "Vue 3D", zp_tap: "touchez-en une pour la tondre", q_mow_edge: "Tondre les bordures de {z}", zm_zones: "Zones", zm_edges: "Bordures", zm_spots: "Ponctuel", zp_hint: "Touchez une zone ou utilisez les flèches pour choisir", zp_sub_never: "Pas encore tondue", dlg_edges: "Tondre les bordures ?", dlg_spots: "Tondre les zones ponctuelles ?", q_no_edges: "Pas de liste de bordures dans la configuration du jardin", q_no_spots: "Pas de zone ponctuelle dans la configuration du jardin",
    go_care: "Ouvrir Entretien", h_used: "{a} h sur {b} utilisées", show_on: "{p} : montrer sur la photo", go_set: "Ouvrir Réglages", h_left: "Environ {n} h restantes", sig_good: "Bon signal", sig_fair: "Signal moyen", sig_weak: "Signal faible",
    pins: "Afficher les pièces sur la tondeuse", dlg_rain: "Tondre malgré la pluie ?", dlg_rain_p: "La pause pluie s'arrête et la tondeuse commence à tondre.", hero: "La tondeuse et sa base", actions: "Actions de la tondeuse", out_on: "Sur la pelouse",
    tab_mow: "Tonte", tab_history: "Historique", live: "En direct", all_zones: "Tout le jardin", opts: "Options", opts_n: "{n} actives", c_mowed: "Tondu", c_today: "Tonte du jour", lights: "Phares", charged: "chargée", h_short: "~{n} h", unknown_l: "inconnu", c_of: "sur {a} m²",
    ring_mowed: "tondu", ring_back: "retour vers {t}", wk7_title: "7 derniers jours", runs_n: "{n} tontes", run_1: "1 tonte", hm: "{h} h {m}", device: "Appareil", grp_beh: "Comportement", grp_safe: "Sécurité", grp_robot: "Robot",
    recharge_at: "Recharge à", resume_at: "Reprise à", z_tap: "touchez-en une pour la tondre", fw_s: "Micrologiciel",
    x_rain_delay: "Attente après la pluie", x_dnd_win: "Heures calmes", x_dirmode: "Motif de tonte", x_angle: "Angle de tonte", x_turning: "Demi-tours", x_slow: "Lent la nuit", x_slow_win: "Heures lentes", x_obs_h: "Plus petit obstacle évité", x_obs_d: "Distance aux obstacles", x_edge_av: "Éviter les obstacles en bordure", x_path_av: "Éviter les obstacles en chemin",
    x_safe_edge: "Bordures prudentes", x_bp: "Reprendre où elle s'est arrêtée", x_nav: "Trajet entre les zones", x_idle_home: "Rentrer à la base au repos", x_chg: "Charger à heures fixes", x_chg_win: "Heures de charge", x_lights: "Éclairage", x_volume: "Volume", x_v_reg: "Annonces courantes", x_v_work: "Annonces de travail", x_v_special: "Annonces spéciales", x_v_err: "Annonces d'erreur", x_voice_lang: "Langue de la voix", x_text_lang: "Langue des textes",
    grp_snd: "Son et langue", grp_map: "Carte", grp_act: "Actions", m_direct: "Direct", m_varied: "Varié", "m_lawn care": "Doux", from: "de", to: "à",
    ac_clear: "Effacer l'erreur", ac_stopret: "Annuler le retour", ac_sync: "Régler l'horloge", ac_make3d: "Refaire la carte 3D", ac_clear_b: "Effacer", ac_stopret_b: "Annuler", ac_sync_b: "Régler", ac_make3d_b: "Refaire", ask_3d: "Refaire la carte 3D ?", ask_3d_p: "Essayé une fois ici : la tondeuse a accepté, est restée sur sa base et n'a rien créé.",
    mp_add: "Ajouter à la carte", mp_nogo: "Zone interdite", mp_wall: "Ligne interdite", mp_spot: "Zone ponctuelle", mp_point: "Point d'entretien", mp_del: "Supprimer", mp_del_q: "Supprimer {z} ?", mp_del_p: "L'élément disparaît de la carte de la tondeuse.", mp_go: "Envoyer", mp_go_q: "Envoyer la tondeuse à {z} ?", mp_mow: "Tondre", mp_off: "Pour modifier la carte ici, activez map_edit dans l'add-on.", mp_hint: "Touchez le plan pour placer", mp_lawn: "Placez-le sur la pelouse", mp_busy: "Pas pendant que la tondeuse travaille", mp_w: "Largeur", mp_l: "Longueur", mp_turn: "Tourner", mp_save: "Enregistrer", mp_name: "Nom de {z}",
    sc_add: "Ajouter une tonte", sc_del: "Supprimer cette tonte", sc_off: "Pour ajouter ou modifier des tontes ici, activez schedule_edit dans l'add-on.", sc_on_q: "Activer {z} ?", sc_on_p: "La tondeuse démarre alors seule aux heures prévues.", sc_turn: "Activer", sc_days: "Jours", sc_time: "Début", sc_nodays: "Choisissez au moins un jour", sc_two: "2 tontes par jour au plus, à des heures différentes", sc_del_q: "Supprimer cette tonte ?", sc_unread: "Ce planning ne se modifie que dans l'app Dreame.",
  },
};
const fill = (s, o) => s.replace(/\{(\w+)\}/g, (_, k) => (o[k] ?? ""));

const STYLE = `
:host{display:block;height:100%}
.screen{
  --font:-apple-system,BlinkMacSystemFont,"SF Pro Display","SF Pro Text",system-ui,"Segoe UI",Roboto,sans-serif; --num:ui-rounded,"SF Pro Rounded",var(--font);
  --accent:#0A84FF; --green:#30D158; --red:#FF453A; --amber:#FF9F0A; --err:#FF6961;
  --label:#fff; --label2:rgba(255,255,255,.8); --label3:rgba(255,255,255,.68);
  --txtsh:0 1px 2px rgba(0,0,0,.45);
  /* Liquid Glass: clear glass on controls, regular glass on panels, a faint lensing rim; no painted bevels */
  --g-fill:linear-gradient(180deg,rgba(255,255,255,.12),rgba(255,255,255,.03) 55%),linear-gradient(rgba(18,22,20,.42),rgba(18,22,20,.42));
  --g-filter:blur(12px) saturate(1.8) brightness(1.04);
  --g-shadow:inset 0 0 14px rgba(255,255,255,.05),0 1px 2px rgba(0,0,0,.14),0 10px 28px -6px rgba(0,0,0,.34);
  --g-rim:linear-gradient(135deg,rgba(255,255,255,.62) 0%,rgba(255,255,255,.16) 20%,rgba(255,255,255,.07) 50%,rgba(255,255,255,.16) 80%,rgba(255,255,255,.44) 100%);
  --p-fill:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,0) 45%),linear-gradient(rgba(16,20,18,.5),rgba(16,20,18,.5));
  --p-filter:blur(34px) saturate(1.8) brightness(.96);
  --p-shadow:inset 0 0 30px rgba(255,255,255,.04),0 1px 2px rgba(0,0,0,.14),0 30px 70px -18px rgba(0,0,0,.55);
  --well-fill:rgba(118,118,128,.24); --well-shadow:inset 0 0 0 .5px rgba(255,255,255,.06);
  --sep:rgba(255,255,255,.12);
  --fill:rgba(118,118,128,.2); --fill-on:rgba(255,255,255,.2); --on-shadow:inset 0 0 0 .5px rgba(255,255,255,.24),0 2px 10px rgba(0,0,0,.2);
  --tint:#1f7a3e; /* the primary green: deep enough for white 13 px text at 4.5:1 */
  --co-fill:rgba(28,30,29,.66); --co-label:#fff; --co-label2:rgba(255,255,255,.8);
  --r-filter:blur(12px) saturate(1.8) brightness(1.04);
}
.screen.day{
  --accent:#007AFF; --green:#28B44C; --amber:#C77700; --err:#D70015;
  --label:#16181d; --label2:rgba(22,24,29,.78); --label3:rgba(22,24,29,.7);
  --txtsh:none;
  --g-fill:linear-gradient(180deg,rgba(255,255,255,.34),rgba(255,255,255,.1) 55%),linear-gradient(rgba(250,250,247,.5),rgba(250,250,247,.5));
  --g-filter:blur(12px) saturate(1.5) brightness(1.04);
  --g-shadow:inset 0 0 14px rgba(255,255,255,.3),0 1px 2px rgba(30,45,30,.1),0 10px 28px -6px rgba(30,45,30,.22);
  --g-rim:linear-gradient(135deg,rgba(255,255,255,.95) 0%,rgba(255,255,255,.4) 20%,rgba(255,255,255,.18) 50%,rgba(255,255,255,.4) 80%,rgba(255,255,255,.8) 100%);
  --p-fill:linear-gradient(180deg,rgba(255,255,255,.24),rgba(255,255,255,0) 45%),linear-gradient(rgba(248,248,245,.62),rgba(248,248,245,.62));
  --p-filter:blur(34px) saturate(1.5) brightness(1.02);
  --p-shadow:inset 0 0 30px rgba(255,255,255,.2),0 1px 2px rgba(30,45,30,.1),0 30px 70px -18px rgba(30,45,30,.3);
  --well-fill:rgba(118,118,128,.16); --well-shadow:inset 0 0 0 .5px rgba(0,0,0,.04);
  --sep:rgba(30,36,30,.12);
  --fill:rgba(118,118,128,.13); --fill-on:rgba(255,255,255,.92); --on-shadow:0 1px 2px rgba(30,45,30,.08),0 3px 10px rgba(30,45,30,.12);
  --tint:#1c7239; /* the primary green on light glass: white 13 px text above 5:1 */
  --co-fill:rgba(255,255,255,.8); --co-label:#16181d; --co-label2:rgba(22,24,29,.76);
  --r-filter:blur(12px) saturate(1.5) brightness(1.04);
}
/* lens refraction (SVG displacement): Chromium only, switched on by a class when the browser supports it */
.screen.fx{--g-filter:url(#lensP) blur(12px) saturate(1.8) brightness(1.04);--r-filter:url(#lensR) blur(12px) saturate(1.8) brightness(1.04)}
.screen.fx.day{--g-filter:url(#lensP) blur(12px) saturate(1.5) brightness(1.04);--r-filter:url(#lensR) blur(12px) saturate(1.5) brightness(1.04)}
/* Reduce Transparency: solid fills, no blur */
@media (prefers-reduced-transparency:reduce){
  .screen.screen.screen{--g-fill:linear-gradient(#2c2c2e,#2c2c2e);--p-fill:linear-gradient(#1c1c1e,#1c1c1e);--co-fill:#2c2c2e;--g-filter:none;--p-filter:none;--r-filter:none}
  .screen.screen.screen.day{--g-fill:linear-gradient(#f2f2f4,#f2f2f4);--p-fill:linear-gradient(#fbfbfc,#fbfbfc);--co-fill:#fff;--g-filter:none;--p-filter:none;--r-filter:none}
  .lg.panel::before,.callout::before,.zl{-webkit-backdrop-filter:none!important;backdrop-filter:none!important}
  .zl{background:#fff}
}
/* Increase Contrast: stronger secondary labels, a solid rim, darker fills */
@media (prefers-contrast:more){
  .screen.screen.screen{--label2:rgba(255,255,255,.9);--label3:rgba(255,255,255,.78);--g-rim:linear-gradient(rgba(255,255,255,.75),rgba(255,255,255,.75));--fill:rgba(118,118,128,.34)}
  .screen.screen.screen.day{--label2:rgba(22,24,29,.9);--label3:rgba(22,24,29,.82);--g-rim:linear-gradient(rgba(60,60,67,.5),rgba(60,60,67,.5));--fill:rgba(118,118,128,.24)}
}
*{box-sizing:border-box;margin:0;padding:0}
.screen{position:relative;width:100%;height:100%;min-height:300px;overflow:hidden;font-family:var(--font);font-variant-numeric:tabular-nums;color:var(--label);-webkit-font-smoothing:antialiased;background:#0f1612;border-radius:var(--ha-card-border-radius,12px);-webkit-user-select:none;user-select:none}
.screen.day{background:#dfe4d6}
button{font-family:inherit;color:inherit;border:0;background:none;cursor:pointer;-webkit-tap-highlight-color:transparent}
button:focus{outline:none}
button:focus-visible,[tabindex]:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
button:disabled{cursor:default;opacity:.45}
svg.g{width:20px;height:20px;flex:none;fill:currentColor}
.t{text-shadow:var(--txtsh)}
.sending{animation:pulse 1s ease-in-out infinite}
@keyframes pulse{50%{opacity:.55}}
@media (prefers-reduced-motion:reduce){.sending,.zl.cur i{animation:none}}

/* Liquid Glass: material on ::before, rim on ::after, so glass can sit on glass */
.lg{position:relative;isolation:isolate;border-radius:999px}
.lg::before{content:"";position:absolute;inset:0;border-radius:inherit;z-index:-1;pointer-events:none;
  background:var(--g-fill);box-shadow:var(--g-shadow);-webkit-backdrop-filter:var(--g-filter);backdrop-filter:var(--g-filter)}
.lg::after{content:"";position:absolute;inset:0;border-radius:inherit;padding:1px;pointer-events:none;z-index:3;background:var(--g-rim);
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude}
.lg.panel::before{background:var(--p-fill);box-shadow:var(--p-shadow);-webkit-backdrop-filter:var(--pf,var(--p-filter));backdrop-filter:var(--pf,var(--p-filter))}
.lg.panel::after{opacity:.8}
/* tiles inside the panel: flat Apple-style fills, no glass on glass */
.lg.tile::before,.lg.empty::before{background:var(--fill);box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none}
.lg.tile::after,.lg.empty::after{display:none}
.lg.round::before{-webkit-backdrop-filter:var(--r-filter);backdrop-filter:var(--r-filter)}
.lg.tint{color:#fff}
.lg.tint::before{background:linear-gradient(var(--tint),color-mix(in srgb,var(--tint) 82%,#000));box-shadow:inset 0 0 14px rgba(255,255,255,.12),0 1px 2px rgba(0,0,0,.16),0 10px 28px -6px rgba(0,70,25,.5)}
.well{position:absolute;inset:0;border-radius:999px;background:var(--well-fill);box-shadow:var(--well-shadow)}
.lens{position:absolute;top:4px;bottom:4px;border-radius:999px;z-index:1;pointer-events:none}
.lens::before{-webkit-backdrop-filter:none;backdrop-filter:none;background:var(--fill-on);box-shadow:var(--on-shadow)}
.lens::after{display:none}

.bg{position:absolute;inset:0;z-index:0}
.first{position:absolute;inset:0 var(--sar,0px) 0 var(--sal,0px);z-index:1} /* the garden runs to the screen edge, the controls stay out of the iOS side insets (_full) */

/* state, directly on the scene */
.state{position:absolute;left:40px;top:30px}
.eyebrow{font-size:13px;font-weight:600;color:var(--label2);letter-spacing:.04em;text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.state h1{margin-top:6px;font-size:60px;line-height:1;font-weight:700;letter-spacing:-.03em;white-space:nowrap}
.state h1 .ttl.err{color:var(--err)}
.state p{margin-top:10px;font-size:17px;font-weight:500;color:var(--label2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.state p.err{color:var(--label)}

/* the garden map: a lit model on the scene, no box */
.garden{position:absolute}
.map{position:absolute;touch-action:manipulation}
.map canvas{position:absolute;display:block;pointer-events:none}
.map .glow{position:absolute;inset:-12%;pointer-events:none;background:radial-gradient(closest-side,rgba(255,226,180,.13),rgba(255,226,180,0));filter:blur(14px)}
.day .map .glow{background:radial-gradient(closest-side,rgba(255,255,240,.5),rgba(255,255,240,0))}
.map>svg{position:absolute;left:0;top:0;overflow:visible;cursor:pointer}
.map.locked>svg{cursor:default}
.sel{fill:rgba(255,255,255,.1);stroke:rgba(255,255,255,.96);stroke-width:2;stroke-linejoin:round;filter:drop-shadow(0 0 2px rgba(10,132,255,1)) drop-shadow(0 0 8px rgba(10,132,255,.8))}
.cur{fill:none;stroke:rgba(255,255,255,.75);stroke-width:1.4;stroke-dasharray:6 5;stroke-linejoin:round}
.lbls{position:absolute;left:0;top:0;pointer-events:none}
.zl{position:absolute;transform:translate(-50%,-50%);height:26px;padding:0 10px;border-radius:999px;display:flex;align-items:center;gap:6px;white-space:nowrap;
  font-size:12.5px;font-weight:650;letter-spacing:.005em;color:#1d2026;background:rgba(255,255,255,.9);
  -webkit-backdrop-filter:blur(12px) saturate(1.8);backdrop-filter:blur(12px) saturate(1.8);box-shadow:0 1px 3px rgba(20,40,20,.25)}
.zl small{font-size:11.5px;font-weight:500;color:rgba(29,32,38,.88);font-family:var(--num)}
.zl.on{background:#0068da;color:#fff;box-shadow:0 1px 3px rgba(0,30,80,.3)}
.zl.on small{color:#fff}
.zl.cur i{width:7px;height:7px;border-radius:50%;background:#1f9d3f;flex:none;animation:pulse 1.6s ease-in-out infinite}
.zl.on.cur i{background:#fff}
.mfoot{position:absolute;left:0;right:0;bottom:0;height:56px;display:flex;align-items:center;justify-content:center}
.mhint{font-size:14px;font-weight:500;color:var(--label2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%;padding:0 8px}
.mhint b{color:var(--label);font-weight:650}
.callout{display:none;align-items:center;gap:10px;height:56px;padding:0 6px 0 18px;border-radius:999px;color:var(--co-label);white-space:nowrap;max-width:100%}
.has-sel .callout{display:flex}.has-sel .mhint{display:none}
.callout::before{background:linear-gradient(var(--co-fill),var(--co-fill))!important;-webkit-backdrop-filter:blur(30px) saturate(1.8)!important;backdrop-filter:blur(30px) saturate(1.8)!important}
.callout .ct{min-width:0}
.callout b{display:block;font-size:15.5px;font-weight:700;overflow:hidden;text-overflow:ellipsis}
.callout small{display:block;font-size:12.5px;font-weight:500;color:var(--co-label2);overflow:hidden;text-overflow:ellipsis}
.callout .go{height:44px;padding:0 20px;font-size:15px;font-weight:700;flex:none;display:flex;align-items:center;gap:7px}
.callout .x{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;flex:none;color:var(--co-label2)}
.setup{position:absolute;inset:0;display:none;align-items:center;justify-content:center;text-align:center;padding:30px;font-size:15px;line-height:1.5;color:var(--label2)}
.setup b{color:var(--label)}
.nomap .setup{display:flex}.nomap .map,.nomap .mfoot{display:none}

/* the one control dock */
.dock{position:absolute;left:24px;right:24px;bottom:20px;height:98px;border-radius:49px;display:flex;align-items:center;gap:14px;padding:0 24px 0 18px}
.dock .vsep{width:1px;align-self:stretch;margin:22px 4px;background:var(--sep);flex:none}
.row{display:flex;align-items:center;gap:12px;flex:none}
.start{text-align:left;display:flex;align-items:center;gap:12px;height:64px;width:250px;padding:0 22px 0 10px;min-width:0}
.start .orb{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;flex:none;background:rgba(255,255,255,.22)}
.start .tx{min-width:0}
.start b{display:block;font-size:20px;font-weight:700;letter-spacing:-.01em;line-height:1.1}
.start small{display:block;font-size:13px;font-weight:500;color:#fff;margin-top:1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rbtn{width:60px;height:60px;border-radius:50%;display:grid;place-items:center;flex:none}
.rbtn svg.g{width:22px;height:22px}
.screen:not(.day) .rbtn{color:#fff}
.stopi{width:18px;height:18px;border-radius:4px;background:var(--red)}
.meter{flex:1;min-width:0;padding:0 4px}
.mhead{display:flex;justify-content:space-between;align-items:baseline;gap:12px;font-size:14px;font-weight:600;color:var(--label2);margin:0 2px 10px}
.mhead span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mhead b{color:var(--label);font-size:15px;font-weight:700;font-family:var(--num);white-space:nowrap}
.bar{position:relative;height:12px}
.bar .well{inset:0}
.bar i{position:absolute;left:0;top:2px;bottom:2px;border-radius:999px;background:var(--green);min-width:8px}
.bar.idle i{display:none}
.mfootl{display:flex;justify-content:space-between;gap:12px;margin:9px 2px 0;font-size:13px;font-weight:500;color:var(--label2);white-space:nowrap}
.mfootl span{overflow:hidden;text-overflow:ellipsis}
.cmdnote{display:none;align-items:center;gap:9px;font-size:14px;font-weight:600;color:var(--label2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:none;max-width:46%}
.cmdnote svg.g{width:17px;height:17px}
.cmdpart .cmdnote{display:flex}
.hidden{display:none!important}

/* right side: one panel, tabs on top */
.main{position:absolute;right:24px;top:24px;border-radius:38px;padding:16px}
.phead{display:flex;align-items:center;height:52px;gap:10px}
.screen:not(.phone) .main:not(.port) .phead{padding-right:var(--sar,0px)} /* 0.5.3.2: the panel runs under the iOS side column, its tabs keep clear of the clock */
.ptitle{display:none}
.seg{position:relative;height:52px;display:flex;padding:4px;flex:none}
.seg button{position:relative;z-index:2;font-size:15px;font-weight:600;color:var(--label2);padding:0 16px;white-space:nowrap;min-height:44px}
.seg button.on{color:var(--label);font-weight:700}
.ptabs{flex:1;min-width:0}
.ptabs button{flex:1;padding:0 10px}
.pane{display:none;position:absolute;left:16px;right:16px;top:84px;bottom:16px;overflow-y:auto;overflow-x:hidden;scrollbar-width:none}
.pane::-webkit-scrollbar{display:none}
.tab-settings .pane.settings,.tab-schedule .pane.schedule,.tab-care .pane.care{display:block}
.ctitle{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:6px 6px 12px}
.ctitle b{font-size:19px;font-weight:700;letter-spacing:-.01em;white-space:nowrap}
.ctitle span{font-size:13.5px;font-weight:500;color:var(--label2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.list{display:flex;flex-direction:column;gap:10px}
.tile{display:flex;align-items:center;gap:14px;min-height:64px;border-radius:24px;padding:10px 12px 10px 18px}
.tile .tx{flex:1;min-width:0}
.tile b{display:block;font-size:16px;font-weight:650;line-height:1.25}
.tile small{display:block;font-size:13px;font-weight:500;color:var(--label2);margin-top:2px;line-height:1.35}
.tile .val{font-family:var(--num);font-size:16px;font-weight:650;white-space:nowrap}
.tile .ro{font-size:12px;font-weight:600;color:var(--label2);white-space:nowrap}
.tile.col{flex-direction:column;align-items:stretch;gap:10px;padding:12px 12px 12px 18px}
.tile.col .hd{display:flex;align-items:center;gap:14px}
.tog{position:relative;width:64px;height:44px;flex:none;display:grid;place-items:center}
.tog i{position:relative;width:51px;height:31px;border-radius:999px;background:rgba(120,120,128,.36);transition:background .2s}
.tog i::after{content:"";position:absolute;left:2px;top:2px;width:27px;height:27px;border-radius:50%;background:#fff;box-shadow:0 2px 6px rgba(0,0,0,.25);transition:transform .2s}
.tog[aria-checked="true"] i{background:#1f9d3f}
.tog[aria-checked="true"] i::after{transform:translateX(20px)}
.step{display:flex;align-items:center;gap:6px;flex:none}
.step button{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;font-size:22px;font-weight:600}
.step .val{min-width:62px;text-align:center}
.tile .seg{height:52px;align-self:stretch}
.tile .seg button{flex:1;padding:0 8px;font-size:14px}
.fw{margin:14px 6px 2px;font-size:13px;font-weight:500;color:var(--label2)}
.sch b{font-family:var(--num);font-size:22px;font-weight:700;letter-spacing:-.01em}
.sch.off b{color:var(--label2)}
.sch .dot{width:10px;height:10px;border-radius:50%;flex:none;background:var(--green)}
.sch.off .dot{background:transparent;box-shadow:inset 0 0 0 1.5px var(--label3)}
.empty{border-radius:28px;padding:26px 24px;display:flex;flex-direction:column;align-items:flex-start;gap:6px}
.empty b{font-size:18px;font-weight:700}
.empty span{font-size:14px;font-weight:500;color:var(--label2);line-height:1.45}
.rings{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:22px}
.ring{position:relative;width:84px;height:84px;margin:0 auto}
.ring svg{width:100%;height:100%;transform:rotate(-90deg)}
.ring circle{fill:none;stroke-width:6.5;stroke-linecap:round}
.ring .bgc{stroke:rgba(255,255,255,.14)}
.day .ring .bgc{stroke:rgba(30,40,30,.1)}
.ring b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-family:var(--num);font-size:24px;font-weight:700;letter-spacing:-.03em}
.ring b u{text-decoration:none;font-size:.5em;font-weight:600;color:var(--label2);margin-left:1px}
.rname{text-align:center;font-size:13px;font-weight:600;color:var(--label2);margin-top:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

/* confirmation */
.scrim{position:absolute;inset:0 calc(-1 * var(--sar,0px)) 0 calc(-1 * var(--sal,0px));z-index:20;display:none;place-items:center;background:rgba(0,0,0,.32)}
.day .scrim{background:rgba(40,50,40,.18)}
.has-dlg .scrim{display:grid}
.dlg{width:400px;max-width:calc(100% - 32px);border-radius:34px;padding:26px 24px 20px;text-align:center;color:var(--co-label)}
.dlg::before{background:linear-gradient(var(--co-fill),var(--co-fill))!important;-webkit-backdrop-filter:blur(40px) saturate(1.8)!important;backdrop-filter:blur(40px) saturate(1.8)!important}
.dlg h3{font-size:22px;font-weight:700;letter-spacing:-.01em}
.dlg p{margin-top:8px;font-size:15px;color:var(--co-label2);font-weight:500;line-height:1.38}
.dlg .bt{display:flex;gap:10px;margin-top:20px}
.dlg .bt button{flex:1;height:54px;font-size:17px;font-weight:650}

/* phone: the garden first, the panels behind a tab bar */
.tabbar{display:none}
.phone .state{left:22px;right:22px;top:16px}
.phone .eyebrow{display:none}
.phone .state h1{font-size:44px;margin-top:0}
.phone .state p{font-size:15px;margin-top:8px}
.phone .main{display:none}
.phone .dock{left:16px;right:16px;bottom:96px;height:auto;flex-direction:column;align-items:stretch;gap:14px;padding:0;border-radius:0}
.phone .dock::before,.phone .dock::after,.phone .dock .vsep{display:none}
.phone .dock .row{gap:10px}
.phone .start{flex:1;width:auto;height:60px}
.phone .meter{order:-1;padding:0 4px}
.phone .mhead{margin-bottom:8px}
.phone .cmdnote{max-width:none;justify-content:center;font-size:13.5px}
.phone.narrow .rbtn{width:52px;height:52px}
.phone .tabbar{display:flex;position:absolute;left:16px;right:16px;bottom:16px;height:64px;padding:4px;z-index:6}
.tab{position:relative;z-index:2;flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:11px;font-weight:600;color:var(--label);min-width:0;min-height:44px}
.tab svg.g{width:24px;height:24px}
.tab.on{font-weight:700}
.phone .ptabs{display:none}
.phone .ptitle{display:block;font-size:28px;font-weight:700;letter-spacing:-.02em;padding-left:6px}
.phone .pane{top:70px;left:14px;right:14px;bottom:14px}
.phone .callout{height:52px}
.phone .callout b{font-size:15px}
.phone .mfoot{height:54px}

/* ===== direction A: aerial photo, glass column ===== */
.map .glow{display:none}
.state{left:20px;top:20px;border-radius:30px;padding:16px 20px 16px;z-index:2}
.state .eyebrow{font-size:13px;font-weight:600;letter-spacing:.09em}
.state h1{font-size:46px;margin-top:2px}
.state p{font-size:15.5px;margin-top:8px;white-space:normal;line-height:1.3}
.day .state::before{background:linear-gradient(rgba(250,250,247,.8),rgba(250,250,247,.8))}
.day .state h1 .ttl.err{color:#b8000f}
.main{left:20px;right:auto;top:200px;border-radius:30px;padding:12px}
.main .pane{left:12px;right:12px;top:76px;bottom:12px}
.seg button{padding:0 10px;font-size:14.5px}
.dock{left:20px;right:auto;bottom:20px;height:auto;border-radius:30px;flex-direction:column;align-items:stretch;gap:14px;padding:16px}
.dock .vsep{display:none}
.dock .row{gap:10px}
.dock .start{flex:1;width:auto;height:60px}
.dock .rbtn{width:52px;height:52px}
.dock .start{padding-right:14px}
.dock .start small{white-space:normal;line-height:1.15;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2}
.dock .meter{order:-1;padding:0 2px}
.dock .mhead{margin-bottom:8px}
.dock .cmdnote{max-width:none;justify-content:center}
.mfoot{height:64px}
.mhint{height:44px;display:flex;align-items:center;padding:0 18px;border-radius:999px;color:var(--label)}
.mhint b{margin-right:4px}
.zl{height:28px;padding:0 11px;box-shadow:0 2px 8px rgba(0,0,0,.35)}
.phone .state{left:12px;right:12px;top:12px;padding:12px 16px 12px;border-radius:26px}
.phone .state h1{font-size:36px}
.phone .state p{font-size:14.5px;margin-top:5px}
.phone .dock{left:12px;right:12px;bottom:90px;padding:12px;gap:10px;border-radius:26px}
.phone .dock::before,.phone .dock::after{display:block}
.phone .dock .vsep{display:none}
.phone .start{height:56px}
.phone .tabbar{left:12px;right:12px;bottom:14px}
.phone .mfoot{height:56px}

/* ===== A v2: live map, trail, sheets, conditions ===== */
.map{transform-origin:0 0;will-change:transform}
.map.anim{transition:transform .38s cubic-bezier(.2,.8,.2,1)}
.garden{touch-action:none}
.zl{transform:translate(-50%,-50%) scale(var(--iz,1))}
canvas.cut{mix-blend-mode:soft-light}
.ov .mower>g,.ov .fx>g,.ov .mpct>g{transition:transform .9s linear}
.ov .mpct text{font:700 13px/1 -apple-system,BlinkMacSystemFont,"SF Pro Text",system-ui,sans-serif;fill:#fff}
.ov .fx .sweep{transform-box:view-box;animation:spin 2.4s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.ov .obs .ob{cursor:pointer}
.ov .route{fill:none;stroke:rgba(255,255,255,.85);stroke-width:2;stroke-dasharray:2 7;stroke-linecap:round;filter:drop-shadow(0 0 3px rgba(0,0,0,.6))}
.ov .zdone{fill:rgba(150,255,170,.07);stroke:rgba(190,255,200,.5);stroke-width:1.2}
.ov .zq{fill:none;stroke:rgba(255,255,255,.45);stroke-width:1.2;stroke-dasharray:3 6}
.zl .pg{font-family:var(--num);font-weight:700;color:#0b7a2c;font-size:11.5px}
.zl .ok{width:14px;height:14px;border-radius:50%;background:#1f9d3f;flex:none;display:grid;place-items:center}
.zl .ok::after{content:"";width:6px;height:3.5px;border:solid #fff;border-width:0 0 1.8px 1.8px;transform:translateY(-1px) rotate(-45deg)}
.gtop{position:absolute;left:12px;right:12px;top:12px;display:flex;flex-direction:column;align-items:flex-start;gap:8px;pointer-events:none;z-index:2}
.alerts{display:flex;flex-wrap:wrap;gap:8px}
.alerts:empty,.chips:empty{display:none}
.al{display:flex;align-items:center;gap:8px;height:40px;padding:0 16px 0 12px;border-radius:999px;font-size:14.5px;font-weight:700;color:#fff;background:rgba(196,22,28,.9);box-shadow:0 6px 22px -4px rgba(150,0,0,.55),inset 0 0 0 .5px rgba(255,255,255,.35);white-space:nowrap}
.al.amber{background:rgba(160,82,0,.92);box-shadow:0 6px 22px -4px rgba(120,60,0,.5),inset 0 0 0 .5px rgba(255,255,255,.35)}
.al svg{width:18px;height:18px;fill:#fff}
.chips{display:flex;flex-wrap:wrap;gap:8px;max-width:100%}
.chip{display:flex;align-items:center;gap:7px;height:34px;padding:0 13px 0 10px;border-radius:999px;font-size:13.5px;font-weight:600;color:var(--co-label);white-space:nowrap;isolation:isolate;position:relative}
.chip::before{content:"";position:absolute;inset:0;border-radius:inherit;z-index:-1;background:var(--co-fill);-webkit-backdrop-filter:blur(24px) saturate(1.8);backdrop-filter:blur(24px) saturate(1.8);box-shadow:inset 0 0 0 .5px rgba(255,255,255,.22),0 4px 14px -4px rgba(0,0,0,.35)}
.chip svg{width:16px;height:16px;fill:currentColor;opacity:.9}
.chip b{font-family:var(--num);font-weight:700}
.chip.warm svg{fill:#ffb340}.day .chip.warm svg{fill:#b25f00}
.chip.cool svg{fill:#64d2ff}.day .chip.cool svg{fill:#0071a4}
.mfoot{justify-content:center;gap:10px}
.mhint,.callout{margin:0 auto;flex:0 1 auto;min-width:0}
.scrub{display:none;align-items:center;gap:8px;height:52px;padding:0 14px 0 4px;border-radius:999px;color:var(--co-label);flex:none}
.scrub::before{background:linear-gradient(var(--co-fill),var(--co-fill))!important}
.scrub .play{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;flex:none}
.scrub .play svg{width:16px;height:16px}
.scrub .rng{width:150px;height:44px;accent-color:#30d158;background:none;cursor:pointer}
.scrub .st{font-size:13px;font-weight:650;white-space:nowrap;min-width:64px;font-family:var(--num)}
.garden.has-trail:not(.has-sel) .scrub{display:flex}
.zb{display:flex;gap:8px;flex:none}
.garden.has-sel .zb{display:none}
.zb button{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;color:var(--label)}
.zb button svg{width:18px;height:18px}
.callout .x{width:44px}
.callout [data-act="zinfo"]{display:none}
.garden.one-sel .callout [data-act="zinfo"]{display:grid}
.pop{position:absolute;display:none;z-index:4;width:320px;border-radius:28px;padding:16px 16px 14px 18px;color:var(--label)}
.pop.on{display:block}
.pop h3{font-size:19px;font-weight:700;letter-spacing:-.01em;margin:4px 44px 2px 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pop .sub2{font-size:13px;font-weight:500;color:var(--label2);margin-bottom:10px}
.pop .x{position:absolute;right:8px;top:8px;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;color:var(--label2)}
.pop .kv{display:grid;grid-template-columns:auto 1fr;gap:8px 14px;font-size:14px;margin:8px 0 4px}
.pop .kv span{color:var(--label2);font-weight:500;white-space:nowrap}
.pop .kv b{font-weight:650;text-align:right;font-family:var(--num);min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pop .pbar{height:6px;border-radius:3px;background:var(--well-fill);margin:12px 0 2px;overflow:hidden}
.pop .pbar i{display:block;height:100%;background:var(--green);border-radius:3px}
.pop .go{margin-top:14px;width:100%;height:48px;border-radius:999px;font-size:15.5px;font-weight:700;display:flex;align-items:center;justify-content:center;gap:8px}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:22px}
.stat{border-radius:20px;background:var(--fill);padding:12px 12px 10px;min-width:0}
.stat b{display:block;font-family:var(--num);font-size:22px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.stat b u{text-decoration:none;font-size:.6em;font-weight:600;color:var(--label2)}
.stat span{display:block;font-size:12.5px;font-weight:600;color:var(--label2);margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.phone .pop{width:auto}
.phone .scrub{padding-right:6px}
.phone .scrub .rng{width:96px}
.phone .scrub .st{display:none}
.phone .zb button:not([data-act="zfit"]):not(.wbtn):not(.m3btn){display:none}
.zb .m3btn{display:none}.garden.has-m3d .zb .m3btn{display:grid}
.m3d{position:absolute;inset:0;z-index:20;background:#04070a;overflow:hidden}.m3d[hidden]{display:none}
.m3d canvas{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab;outline:none}.m3d canvas:active{cursor:grabbing}.m3d canvas:focus-visible{box-shadow:inset 0 0 0 3px var(--tint,#0a84ff)}
.m3top{position:absolute;top:12px;left:12px;right:12px;display:flex;justify-content:space-between;align-items:center;gap:8px;pointer-events:none}.m3top>*{pointer-events:auto}
.m3t{height:36px;line-height:36px;padding:0 14px;border-radius:18px;font-size:15px;color:var(--label)}
.m3msg,.m3hint{position:absolute;left:50%;transform:translateX(-50%);padding:8px 14px;border-radius:18px;font-size:13px;font-weight:600;color:var(--label);white-space:nowrap;max-width:calc(100% - 24px);overflow:hidden;text-overflow:ellipsis}
.m3msg{top:50%}.m3msg:empty{display:none}.m3hint{bottom:14px}
.zb .wbtn{display:none}.garden.has-wifi .zb .wbtn{display:grid}.garden.wifi-on .zb .wbtn{background:var(--tint,#0a84ff);color:#fff}
.wleg{display:none;align-items:center;gap:8px;height:36px;padding:0 14px;border-radius:18px;font-size:13px;font-weight:600;color:var(--label)}
.garden.wifi-on .wleg{display:flex;animation:mgWleg .55s .35s both cubic-bezier(.2,.9,.3,1.15)}
@keyframes mgWleg{from{opacity:0;transform:translateY(10px) scale(.94)}}
.garden.wifi-on .zb .wbtn svg{animation:mgWpop .5s cubic-bezier(.2,.9,.3,1.4)}
@keyframes mgWpop{40%{transform:scale(1.25)}}
@media (prefers-reduced-motion:reduce){.garden.wifi-on .wleg,.garden.wifi-on .zb .wbtn svg{animation:none}}.garden.wifi-on .mhint{display:none}
.phone .garden.wifi-on .scrub{display:none!important}.phone .wleg i{width:52px}
.wleg i{width:72px;height:8px;border-radius:4px;background:linear-gradient(90deg,hsl(0 85% 52%),hsl(45 90% 52%),hsl(120 70% 45%))}
.phone .garden.has-trail:not(.has-sel) .mhint{visibility:hidden}
.phone .chip{height:30px;font-size:12.5px;padding:0 10px 0 8px}
.phone .al{height:36px;font-size:13.5px}
.garden:not(.zoomed) .zb [data-act="zfit"],.garden:not(.zoomed) .zb [data-act="zout"]{display:none}
.narrow .scrub{padding-right:6px}.narrow .scrub .rng{width:96px}.narrow .scrub .st{display:none}
.narrow.has-trail:not(.has-sel) .mhint{display:none}
@media (prefers-reduced-motion:reduce){.ov .mower>g,.ov .fx>g,.ov .mpct>g,.map.anim{transition:none}.ov .fx .sweep{animation:none}}

/* ===== A v3: the mower on the left, the panel with the map on the right, one control bar ===== */
.stage{position:absolute;overflow:visible}
.hwrap{position:absolute;isolation:isolate}
.hwrap::before{content:"";position:absolute;left:-12%;right:-12%;top:-8%;bottom:8%;z-index:0;pointer-events:none;background:radial-gradient(closest-side,rgba(255,222,170,.2),rgba(255,222,170,0));filter:blur(8px)}
.day .hwrap::before{background:radial-gradient(closest-side,rgba(255,255,250,.7),rgba(255,255,250,0))}
.hm{position:absolute;left:0;width:100%;z-index:1;pointer-events:none;transition:opacity .6s ease,filter .6s ease;filter:var(--hf,none) drop-shadow(0 16px 20px rgba(0,0,0,.38))}
.hm{top:0;height:100%}
.night{--hf:brightness(.94)}
.off{--hf:grayscale(.85) brightness(.85)}
.hls{position:absolute;inset:0;z-index:3;pointer-events:none}.stage:not(.pins) .hls{display:none}
.hpin{position:absolute;inset:0;z-index:2;padding:0;border:0;background:none;border-radius:28px;cursor:pointer}.hpin:focus-visible{outline:2px solid var(--label);outline-offset:4px}
/* hero status styles: colours by state */
.t-ok,.t-chg{--c:#5CF08A}.t-warn{--c:#FFB340}.t-cold{--c:#8FD6FF}.t-err{--c:#FF6259}.t-info{--c:#7CC4FF}.t-dim{--c:#9AA3AD}
.day .t-ok,.day .t-chg{--c:#20b04a}.day .t-warn{--c:#d27a00}.day .t-cold{--c:#2f9ee6}.day .t-err{--c:#e0342b}.day .t-info{--c:#1f86e0}.day .t-dim{--c:#8a929b}
.hls .hp,.hls .hpop{pointer-events:auto}
.hk{position:absolute;transform:translate(-50%,-50%)}
.hp{min-width:44px;width:max-content;height:44px;display:grid;place-items:center;padding:0;border:0;background:none;cursor:pointer;color:#fff;font:inherit}
.hpv{display:flex;align-items:center;justify-content:center;gap:6px;height:calc(30px*var(--hs));min-width:calc(30px*var(--hs));padding:0 calc(7px*var(--hs));border-radius:999px;box-sizing:border-box;
  background:rgba(14,16,18,.55);-webkit-backdrop-filter:blur(12px) saturate(1.6);backdrop-filter:blur(12px) saturate(1.6);box-shadow:inset 0 0 0 .5px rgba(255,255,255,.35),0 0 0 1.5px color-mix(in srgb,var(--c) 75%,transparent),0 4px 12px -4px rgba(0,0,0,.5)}
.hpv svg{width:calc(15px*var(--hs));height:calc(15px*var(--hs));fill:var(--c);flex:none}
.hp b{display:none;font-family:var(--num);font-size:13px;font-weight:700;white-space:nowrap}
.hp:hover b,.hp:focus-visible b,.hp.open b{display:block}
.day .hpv{background:rgba(255,255,255,.78);color:#16181d;box-shadow:inset 0 0 0 .5px rgba(0,0,0,.08),0 0 0 1.5px color-mix(in srgb,var(--c) 75%,transparent),0 4px 12px -4px rgba(30,45,30,.3)}
.hpop{position:absolute;transform:translate(-50%,-50%);z-index:6;width:max-content;min-width:180px;max-width:250px;padding:12px 14px 13px;border-radius:20px;display:flex;flex-direction:column;align-items:flex-start;gap:3px}
.hpop .ht{font-size:11.5px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:var(--label2)}
.hpop .hv{font-family:var(--num);font-size:24px;font-weight:700;color:var(--label);line-height:1.15}
.hpop small{font-size:13px;color:var(--label2)}
.hpop .hc{margin-top:8px;align-self:stretch}
.under{display:flex;justify-content:center;margin:2px 0 16px}
.uwrap{position:relative;height:min(300px,42vh);max-width:100%;--hs:.92}
.uwrap img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;filter:drop-shadow(0 10px 18px rgba(0,0,0,.35))}
.uls{position:absolute;inset:0}
.hl{position:absolute;transform:translate(-50%,-50%);padding:calc(5px*var(--hs)) calc(10px*var(--hs)) calc(6px*var(--hs));border-radius:calc(12px*var(--hs));white-space:nowrap;color:#fff;
  background:rgba(16,18,20,.66);-webkit-backdrop-filter:blur(10px) saturate(1.6);backdrop-filter:blur(10px) saturate(1.6);box-shadow:inset 0 0 0 .5px rgba(255,255,255,.3),0 4px 14px -4px rgba(0,0,0,.45)}
.hl b{display:block;font-family:var(--num);font-size:calc(16px*var(--hs));font-weight:700;line-height:1.15;letter-spacing:-.01em}
.hl small{display:block;font-size:calc(11px*var(--hs));font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:rgba(255,255,255,.86);margin-top:1px}
.day .hl{background:rgba(255,255,255,.8);color:#16181d;box-shadow:inset 0 0 0 .5px rgba(0,0,0,.08),0 4px 14px -4px rgba(30,45,30,.3)}
.day .hl small{color:rgba(22,24,29,.76)}
.hl.warn b{color:#ffb340}.day .hl.warn b{color:#874500}
.hl.chg b{color:#6cf59a}.day .hl.chg b{color:#1b7431}
.hchips{position:absolute;display:flex;flex-wrap:wrap;justify-content:center;gap:10px;z-index:2}
.hchips:empty{display:none}
.hc{display:flex;align-items:center;gap:8px;min-height:44px;padding:0 16px 0 13px;font-size:14.5px;font-weight:600;color:var(--label);white-space:nowrap}
.hc svg{width:17px;height:17px;fill:currentColor;flex:none}
.hc b{font-family:var(--num);font-weight:700;color:var(--label2);margin-left:2px}
.hc.on b{color:#5CF08A}.day .hc.on b{color:#1b7431}
.hc.warm svg{fill:#64d2ff}.day .hc.warm svg{fill:#0068da}
.hc.ro{cursor:default}
.pills{display:flex;gap:8px;flex:none;margin-left:auto}
.pills:empty{display:none}
.main.slim .pills .chip:nth-child(n+2){display:none}
.chip.now svg{fill:#ffd60a}.day .chip.now svg{fill:#9a6a00}
.dlg .bt .danger::before{background:linear-gradient(#c4161c,#c4161c)!important}
.sub2{font-size:14px!important;font-weight:500;color:var(--label2);margin-top:4px!important}
.sub2:empty{display:none}
.hgt{display:flex;flex-direction:column;justify-content:center;min-width:0}
.hh{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-size:14px;font-weight:600;color:var(--label2);padding:0 2px;white-space:nowrap}
.hh b{color:var(--label);font-family:var(--num);font-size:15px;font-weight:700}
.hr{-webkit-appearance:none;appearance:none;width:100%;height:36px;background:none;margin:0;cursor:pointer;--p:50%}
.hr:disabled{cursor:default;opacity:.5}.hr.unk::-webkit-slider-thumb{visibility:hidden}
.hr::-webkit-slider-runnable-track{height:8px;border-radius:999px;background:linear-gradient(90deg,rgba(255,255,255,.92) var(--p),var(--well-fill) var(--p))}
.day .hr::-webkit-slider-runnable-track{background:linear-gradient(90deg,var(--tint) var(--p),var(--well-fill) var(--p))}
.hr::-webkit-slider-thumb{-webkit-appearance:none;appearance:none;width:42px;height:28px;margin-top:-10px;border-radius:999px;background:#fff;box-shadow:0 2px 8px rgba(0,0,0,.32),inset 0 0 0 .5px rgba(0,0,0,.08)}
.hr::-moz-range-track{height:8px;border-radius:999px;background:var(--well-fill)}
.hr::-moz-range-progress{height:8px;border-radius:999px;background:rgba(255,255,255,.92)}
.hr::-moz-range-thumb{width:42px;height:28px;border:0;border-radius:999px;background:#fff;box-shadow:0 2px 8px rgba(0,0,0,.32)}
.ht{display:flex;justify-content:space-between;font-size:12px;font-weight:500;color:var(--label2);padding:0 2px}
.dmode .seg{height:52px}
.dmode .seg button{flex:1;padding:0 10px;font-size:14.5px}
/* tablet */
.screen:not(.phone) .state{padding:2px 4px 0;border-radius:0}
.screen:not(.phone) .state::before,.screen:not(.phone) .state::after{display:none}
.screen:not(.phone) .state h1{font-size:56px}.screen.fold .state h1{font-size:42px}
.screen:not(.phone) .state .eyebrow,.screen:not(.phone) .state p{text-shadow:var(--txtsh)}
.screen:not(.phone) .garden{border-radius:24px;overflow:hidden;z-index:2}
.phone .garden{border-radius:26px;overflow:hidden}
.screen:not(.phone) .main{right:auto;border-radius:34px}
.screen:not(.phone) .ptabs{flex:0 1 auto;width:auto}
.screen:not(.phone) .ptabs button{flex:none;padding:0 16px}
.screen:not(.phone) .dock{right:auto;flex-direction:row;flex-wrap:wrap;align-items:center;gap:12px 18px;padding:14px 18px;border-radius:34px}
.screen:not(.phone) .dock .row{flex:none}
.screen:not(.phone) .dock .start{width:240px;flex:none}
.screen:not(.phone).cmdoff .dock .start{width:272px}
.screen:not(.phone) .dock .vsep{display:block;width:1px;align-self:stretch;margin:8px 0;background:var(--sep)}
.screen:not(.phone) .hgt{flex:1 1 220px}
.screen:not(.phone) .dmode{flex:1.5 1 300px;min-width:280px}
.screen:not(.phone) .cmdnote{max-width:none}
/* phone */
.phone .stage{border-radius:26px}
.phone .hchips{flex-direction:column;flex-wrap:nowrap;align-items:stretch;gap:8px}
.phone .hc{width:128px;min-height:46px;white-space:normal;line-height:1.15;padding:6px 10px;border-radius:16px;font-size:13px;text-align:left}
.phone .hc b{display:none}.phone .hc.ro b{display:inline;margin-left:auto}
.phone .hc.on{box-shadow:inset 0 0 0 1.5px rgba(92,240,138,.75)}
.phone .sub2,.phone .dmode,.phone .dock .vsep{display:none!important}
.phone.cmdpart .dock:has(.start.hidden){flex-direction:row;flex-wrap:wrap;align-items:center}
.phone.cmdpart .dock:has(.start.hidden) .row{flex:none}
.phone.cmdpart .dock:has(.start.hidden) .cmdnote{flex:1 1 0;min-width:0;white-space:normal;justify-content:flex-start;line-height:1.25}
.phone.cmdpart .dock:has(.start.hidden) .hgt{flex:1 1 100%}
.halerts{position:absolute;left:8px;right:8px;top:8px;z-index:5;display:flex;flex-direction:column;gap:6px}
.halerts .al{height:auto;min-height:32px;padding:6px 12px 6px 10px;font-size:12.5px;white-space:normal;line-height:1.2}
.phone .hgt{gap:0}.phone .ht{display:none}.phone .hpop .ht{display:block}
/* a phone on its side (short landscape): the dock on one row, the "some commands off" hint dropped while the main button shows */
.phone.short .dock{flex-direction:row;align-items:center;gap:12px;padding:10px}.phone.short .dock .row{flex:2 1 0;min-width:0}.phone.short .dock .hgt{flex:1 1 0}.phone.short .hr{height:32px}.phone.short .dock:has(.start:not(.hidden)) .cmdnote{display:none}.phone.short.cmdpart .dock:has(.start.hidden) .hgt{flex:1 1 0}
/* ===== at a glance: mow-ready verdict, last and next run, the week, quick mow (left column, or the Schedule pane) ===== */
.rv{display:flex;align-items:center;gap:8px;font-size:18px;font-weight:700;letter-spacing:-.01em;line-height:1.25;margin:0 2px 8px}
.rv svg{width:20px;height:20px;fill:var(--c);flex:none}
.rv span{min-width:0}
.rcs{display:flex;flex-wrap:wrap;gap:8px}
.rc{min-height:44px;padding:0 14px 0 11px;font-size:14px;gap:7px}
.zwrap{position:relative;padding-top:2px}
.zp{position:relative;display:grid;grid-template-columns:repeat(var(--zn,4),minmax(0,1fr));gap:8px;padding:4px 0 6px}
.phone .zp{display:flex;overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x proximity;scrollbar-width:none;touch-action:pan-x}
.zp::-webkit-scrollbar{display:none}.zp.scroll{display:flex;overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x proximity;scrollbar-width:none;touch-action:pan-x}.zp.scroll .zc{flex:none;width:112px;scroll-snap-align:start}
.zc{position:relative;min-width:0;min-height:108px;display:flex;flex-direction:column;align-items:flex-start;text-align:left;justify-content:flex-start;gap:1px;padding:6px 6px 8px;border-radius:20px;color:var(--label)}
.phone .zc{flex:none;width:132px;scroll-snap-align:start}
.zc::before{background:var(--fill)!important;box-shadow:none!important;-webkit-backdrop-filter:none!important;backdrop-filter:none!important}
.zc.on::before{background:var(--fill-on)!important;box-shadow:var(--on-shadow),0 0 0 2px color-mix(in srgb,var(--label) 88%,transparent)!important}
.zsv{position:relative;width:100%;aspect-ratio:112/58;display:block;flex:none;overflow:hidden;border-radius:12px}
.zsv svg{width:100%;height:100%;display:block;overflow:visible}
.zsf{fill:color-mix(in srgb,var(--green) 42%,transparent);stroke:var(--green);stroke-width:2.2;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.zso{fill:none;stroke:var(--green);stroke-width:3;stroke-linejoin:round;stroke-dasharray:5 3;vector-effect:non-scaling-stroke}
.zs1{fill:color-mix(in srgb,var(--green) 55%,transparent)}.zs2{fill:none;stroke:var(--green);stroke-width:2;stroke-dasharray:4 3}
.zbot{position:absolute;width:auto;filter:drop-shadow(0 1px 2px rgba(0,0,0,.6));pointer-events:none}
.zc b{font-size:15px;font-weight:700;line-height:1.2;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:5px}
.zc small{font-size:12.5px;font-weight:550;color:var(--label2);line-height:1.25;white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis}
.zc.on small,.day .zc small{color:var(--label)}
.zpg{display:block;width:100%;height:4px;border-radius:2px;background:var(--well-fill);margin-top:4px;overflow:hidden}.zpg i{display:block;height:100%;background:var(--green)}
.zrow{display:flex;gap:8px;align-items:center;margin-top:2px}
.zseg{height:52px;flex:none}.zseg button{padding:0 11px;font-size:13.5px}.zseg button.off{color:var(--label3)}
.zgo{flex:1;min-width:0;height:56px;display:flex;align-items:center;justify-content:center;gap:9px;padding:0 18px;font-size:17px;font-weight:700;color:#fff;box-shadow:0 6px 20px rgba(31,122,62,.35)}.zgo.off{box-shadow:none}
.zgo span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.zgo.off{color:var(--label)}.zgo.off svg{opacity:.9}
.zf{fill:color-mix(in srgb,var(--green) 8%,transparent);stroke:#fff;stroke-width:2.5;stroke-linejoin:round;stroke-dasharray:8 6;animation:zfm 1.1s linear infinite;filter:drop-shadow(0 0 6px rgba(48,209,88,.9))}
.zf.ze{fill:none;stroke:var(--green);stroke-width:4}
@keyframes zfm{to{stroke-dashoffset:-14}}
.phone .zrow{flex-wrap:wrap}.phone .zseg{flex:1 1 100%}.phone .zseg button{flex:1;padding:0 8px}.phone .zgo{flex:1 1 100%}
.rc svg{fill:var(--c)}
.rc[aria-expanded="true"]::before{background:var(--fill-on)}
.day .rc[aria-expanded="true"]{color:#16181d}
.rbub,.qnote{position:absolute;z-index:8;left:0;max-width:min(340px,100%);padding:10px 14px 11px;border-radius:18px;font-size:13.5px;font-weight:550;line-height:1.35;color:var(--label)}
.rbub b{display:block;font-size:12px;font-weight:650;letter-spacing:.04em;text-transform:uppercase;color:var(--label2);margin-bottom:2px}
.lr{flex:1 1 150px;min-width:0;min-height:44px;display:flex;flex-direction:column;justify-content:center;gap:5px;text-align:left;border-radius:14px;padding:2px 0}
.lr>span{display:flex;align-items:baseline;gap:7px;white-space:nowrap;min-width:0}
.lr small{font-size:12.5px;font-weight:600;color:var(--label2);flex:none;min-width:58px}
.lr b{font-size:14.5px;font-weight:700;font-family:var(--num);overflow:hidden;text-overflow:ellipsis}
.lr i{font-style:normal;font-size:12.5px;font-weight:500;color:var(--label2);overflow:hidden;text-overflow:ellipsis}
.wk{display:flex;gap:2px;flex:none}
.wd{width:44px;height:62px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:5px;border-radius:12px;padding-bottom:3px}
.wd i{width:12px;height:var(--h,3px);min-height:3px;border-radius:4px;background:var(--well-fill);box-shadow:var(--well-shadow)}
.wd.run i{background:var(--green)}
.wd span{font-size:11.5px;font-weight:600;color:var(--label2)}
.wd.now span{color:var(--label);font-weight:800}
.wd.on{background:var(--fill-on);box-shadow:var(--on-shadow)}
.wd:disabled{opacity:1}
.phone .rc{width:auto;min-height:44px;border-radius:999px;padding:0 14px 0 11px;white-space:nowrap;line-height:normal}
.wnote{flex:1 1 100%;font-size:13px;font-weight:500;color:var(--label2);padding:0 2px 2px}
.zgo.off{cursor:not-allowed}
.qnote{margin-top:6px}
.hot .hpv{box-shadow:inset 0 0 0 .5px rgba(255,255,255,.35),0 0 0 2px color-mix(in srgb,var(--c) 85%,transparent),0 0 14px 2px color-mix(in srgb,var(--c) 45%,transparent)}
button.hsm{min-height:44px;height:auto;font:inherit;border:0;cursor:pointer;display:block}button.hsm b{display:block}
button.lamp{min-width:44px}
.hgo{margin-top:8px;align-self:stretch}
@media (prefers-reduced-motion:reduce){.live .mbot i,.hhalo .run,.hhalo .rg,.hic.hold,.zf{animation:none!important}.hhalo .run{display:none}.hm,.hs{transition:none}}
/* ===== 0.5: a dusk garden stage, three columns, six tabs ===== */
.bg{overflow:hidden;background:radial-gradient(120% 75% at 50% 0%,#1f3d25 0%,#0d1c11 58%,#081209 100%)}
.bg i{position:absolute;left:0;right:0;pointer-events:none;display:block}
.bg .hedge{top:0;height:60%;background-repeat:repeat;background-size:230px auto;opacity:.5;filter:blur(1.2px) brightness(.55)}
.bg .floor{top:56%;height:80%;left:-30%;right:-30%;transform-origin:50% 0;transform:perspective(500px) rotateX(58deg);background-size:auto,170px auto;opacity:.9;filter:brightness(.6)}
.bg .shade{top:0;bottom:0;background:radial-gradient(ellipse 70% 60% at 50% 45%,transparent 35%,rgba(0,0,0,.5) 100%),linear-gradient(rgba(0,0,0,.3),transparent 25%,transparent 75%,rgba(0,0,0,.45))}
.day .bg{background:linear-gradient(#cdd9c3,#e2e9d8 60%,#ebefe4)}
.day .bg .hedge{opacity:.3;filter:blur(1.2px) brightness(1.2) saturate(.75)}
.day .bg .floor{opacity:.4;filter:brightness(1.2) saturate(.75)}
.day .bg .shade{background:radial-gradient(ellipse 70% 60% at 50% 45%,transparent 40%,rgba(240,244,234,.65) 100%)}
.lcol{position:absolute;z-index:2;display:flex;flex-direction:column;gap:12px}
.lcol:empty{display:none}
.lcol.row{flex-direction:row;align-items:stretch}.lcol.row .scard{flex:1 1 0;min-width:0}.lcol.row .rsen{align-self:center}
.scard{border-radius:24px;padding:13px 18px 14px}
.scard .k{font-size:12.5px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--label2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.scard .v{margin-top:4px;font-size:26px;font-weight:600;font-family:var(--num);letter-spacing:-.02em;line-height:1.1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.scard .v small{font-size:15px;font-weight:500;color:var(--label2);letter-spacing:0;margin-left:4px;font-family:var(--font)}
.scard .s{margin-top:3px;font-size:12.5px;font-weight:500;line-height:1.3;color:var(--label2)}
.b2{display:block;height:5px;border-radius:3px;background:var(--well-fill);margin-top:10px;overflow:hidden}
.b2 i{display:block;height:100%;border-radius:3px;background:var(--c,var(--green))}
.scard.t-warn{--c:#fbbf24}.day .scard.t-warn{--c:#c98a00}
.rsen{align-self:flex-start;min-height:44px;padding:0 16px 0 14px;gap:9px}
.rsen .dot{width:9px;height:9px;border-radius:50%;background:var(--c);box-shadow:0 0 8px var(--c);flex:none}
.rsen b{font-weight:500;color:var(--label2)}
.stage{position:absolute;overflow:visible;z-index:1}
.stage::before,.stage::after{display:none}
.ring{position:absolute;left:0;top:0;overflow:visible;pointer-events:none;z-index:0}
.ring .tk{fill:none;stroke:rgba(255,255,255,.09);stroke-width:8}
.ring .ar{fill:none;stroke:var(--c);stroke-width:8;stroke-linecap:round;filter:drop-shadow(0 0 10px color-mix(in srgb,var(--c) 70%,transparent))}
.day .ring .tk{stroke:rgba(0,0,0,.1)}
.hground{position:absolute;left:0;top:0;overflow:visible;z-index:0;pointer-events:none}
.hground ellipse{fill:color-mix(in srgb,var(--c) 10%,transparent);stroke:color-mix(in srgb,var(--c) 35%,transparent);stroke-width:1.5}
.big{position:absolute;transform:translateX(-50%);text-align:center;z-index:2;white-space:nowrap;pointer-events:none}
.big b{display:block;font-family:var(--num);font-size:calc(84px*var(--hs));font-weight:600;letter-spacing:-.04em;line-height:1;text-shadow:var(--txtsh)}
.big b u{text-decoration:none;font-size:.4em;font-weight:500;margin-left:2px;color:var(--label2)}
.big span{display:block;margin-top:calc(8px*var(--hs));font-size:max(12.5px,calc(15px*var(--hs)));font-weight:500;color:var(--label2);text-shadow:var(--txtsh)}
.big.none b{display:none}
.day .big span,.day .big b u,.phone.day .scard .k,.phone.day .scard .v small{color:var(--label)}
.ustage{position:absolute;inset:0;display:none;align-items:center;justify-content:center}
.stage.under .ustage{display:flex}.stage.under .hwrap,.stage.under .ring,.stage.under .big{display:none}
.under{flex-direction:column;align-items:center}.ustage .under{margin:0;width:100%;height:100%;justify-content:center}.ustage .uwrap{height:min(64%,520px);--hs:1}
.screen:not(.phone):not(.tab-map):not(.tab-mow) .garden{display:none}
.garden.live{cursor:pointer}.garden.live .ov .mpct,.garden.live .ov .obs{display:none}.garden.live .gtop,.garden.live .mfoot,.garden.live .pop,.garden.live .lbls,.garden.live .m3d{display:none!important}
.main{z-index:3}
.screen:not(.phone) .garden{z-index:4}
.screen:not(.phone) .ptitle,.pills{display:none}
.screen:not(.phone) .ptabs{flex:1 1 auto;width:100%}
.screen:not(.phone) .ptabs button,.ptabs button{flex:1 1 auto;padding:0 6px;min-width:44px;white-space:nowrap}
.screen:not(.phone) .main.slim .ptabs button{font-size:13px;padding:0 3px}
.tab-mow .pane.mow,.tab-map .pane.map{display:flex;flex-direction:column;overflow:hidden}
.tab-history .pane.history{display:block}
.sec{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:22px;margin:4px 4px 10px;font-size:13px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--label2)}
.sec b{font-weight:600;white-space:nowrap}
.sec em{font-style:normal;text-transform:none;letter-spacing:0;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.sec.hidden{display:none}
.slot{flex:none;height:var(--slot,190px);border-radius:20px;background:var(--fill)}
.mrest{flex:1;min-height:0;overflow-y:auto;scrollbar-width:none;margin-top:14px}.mrest::-webkit-scrollbar{display:none}
.zhost .quick{position:relative;margin:0 0 14px}
.quick>.ctitle,.glance>.ctitle{display:none}
.zth{width:100%;height:100%;object-fit:cover;border-radius:12px;display:block}
.zth.ze{outline:2px dashed var(--green);outline-offset:-3px}
.ochips{display:flex;flex-wrap:wrap;gap:8px}
.ochip,.lchip{min-height:44px;padding:0 16px 0 14px;border-radius:22px;display:inline-flex;align-items:center;gap:9px;font-size:14.5px;font-weight:550;color:var(--label)}
.ochip i,.lchip i{width:8px;height:8px;border-radius:50%;background:var(--label3);flex:none}
.ochip.on i,.lchip.on i{background:var(--green);box-shadow:0 0 8px var(--green)}
.ochip b{font-weight:500;color:var(--label2)}
.mslot{flex:1;min-height:200px}.layers{flex:none;display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}.phone .layers{display:none}.lchip{font-size:13.5px}
.screen:not(.phone) .garden .zb .m3btn,.screen:not(.phone) .garden .zb .wbtn{display:none!important}.garden.nopath .cut,.garden.nopath .trl{visibility:hidden}
.ov .ngo{fill:rgba(255,69,58,.22);stroke:#ff6961;stroke-width:1.6;stroke-dasharray:5 4}.main.port .mlist{display:none}
.ov .spt{fill:rgba(92,240,138,.2);stroke:#5CF08A;stroke-width:1.6}.ov .mpt{fill:#7CC4FF;stroke:#fff;stroke-width:2}.ov .drf{fill:rgba(255,255,255,.28);stroke:#fff;stroke-width:2.4;stroke-dasharray:6 4}.ov .drf.wall{stroke-width:4}
.mebar{position:absolute;left:8px;right:8px;bottom:8px;z-index:6;padding:8px 10px;border-radius:20px;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:6px 10px;font-size:13.5px;font-weight:600}.mebar[hidden],.garden.live .mebar{display:none}.pane.map .mebar{position:relative;left:auto;right:auto;bottom:auto;flex:none;margin-top:10px}.pane.map.editing .layers,.pane.map.editing .mlist{display:none}.mebar .sl{display:flex;align-items:center;gap:6px}.mebar .sl>span{font-size:13px;font-weight:500;color:var(--label2)}
.garden.editing .mfoot,.garden.editing .pop,.garden.editing .lbls{display:none}.mebar .mt{flex:1 1 100%;display:flex;justify-content:space-between;gap:10px}.mebar .mt small{font-weight:500;color:var(--label2)}.mebar .step button{width:44px;height:44px}.mebar .step .val{min-width:52px;font-size:14px}
.abtn{min-height:44px;padding:0 16px;border-radius:22px;font-size:14.5px;font-weight:600;flex:none}.abtn.del{color:#ff8a80}.abtn[disabled]{opacity:.45}.abtns{display:flex;flex-wrap:wrap;gap:8px}
.inp{height:44px;min-width:0;padding:0 12px;border:0;border-radius:14px;background:rgba(120,120,128,.24);color:var(--label);font:600 16px/1 inherit;font-family:inherit;color-scheme:dark}.day .inp{color-scheme:light}select.inp{max-width:56%}.inp option{color:#111;background:#fff}.inp.sending{opacity:.55}.inp[disabled]{opacity:.5}
.win{display:flex;align-items:center;gap:6px;flex:none}.win span{font-size:13px;color:var(--label2)}.win .inp{width:96px;padding:0 8px}.tile.wrap{flex-wrap:wrap;row-gap:8px}.tile.wrap .inp.nm{flex:1 1 140px}
.dayc{display:flex;flex-wrap:wrap;gap:6px}.dayc button{min-width:46px;height:44px;padding:0 10px;border-radius:22px;font-size:14px;font-weight:600}.dayc button.on{background:var(--tint);color:#fff}.sched{display:flex;flex-direction:column;align-items:stretch;gap:12px}.sched .err{color:#ff8a80;font-size:13.5px;font-weight:500}
.drow .abtn{margin:0 -8px 0 0}.mlist{flex:none;max-height:min(42%,calc(100% - 340px));overflow-y:auto;scrollbar-width:none;margin-top:14px}.mlist::-webkit-scrollbar{display:none}
.zli .zn{display:flex;align-items:center;gap:8px;min-width:0}.zli b{font-weight:600}.zli small{color:var(--label2);font-size:14px}.zli .dot{width:9px;height:9px;border-radius:50%;background:var(--label3);flex:none;margin-right:2px}
.zli.now .dot{background:var(--green);box-shadow:0 0 8px var(--green)}
.cpart{flex-wrap:wrap;row-gap:0;min-height:56px;padding:12px 14px 12px 16px}.cpart .b2{flex:1 1 100%;margin:8px 0 0}.cpart .tx{display:flex;align-items:baseline;gap:7px;flex-wrap:wrap}.cpart small{margin:0}
.t-err{--c:#FF6259}.cpart.t-warn .b2 i,.ucard.t-warn .b2 i{background:#FBBF24}
.dlist{flex-direction:column;align-items:stretch;gap:0;padding:4px 16px;min-height:0}.drow{display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:44px;font-size:15px;font-weight:500}.drow+.drow{border-top:1px solid var(--sep,rgba(255,255,255,.1))}.drow .val{font-size:14.5px;font-weight:500;color:var(--label2)}
.um{position:absolute;transform:translate(-50%,-50%);width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:var(--c);box-shadow:0 0 0 3px rgba(0,0,0,.25),0 0 12px var(--c);color:#10240f;font-size:13px}.um.t-warn{--c:#FBBF24}
.um{border:0;padding:0;cursor:pointer;font:inherit;font-size:13px;z-index:2;transition:transform .35s cubic-bezier(.2,.9,.3,1.3)}.um::after{content:"";position:absolute;inset:-9px;border-radius:50%}.um[data-k=blades]::after{inset:-34px}.um.on{transform:translate(-50%,-50%) scale(1.2)}
.uall{transition:opacity .35s}.under:not([data-on=""]) .uall{opacity:.3}
.uwrap .uspot{opacity:0;filter:none;pointer-events:none;transition:opacity .35s;-webkit-mask:var(--sp);mask:var(--sp)}.uspot.on{opacity:1}.uspot.on[data-k=blades]{animation:mgUspin 1.4s cubic-bezier(.3,.1,.2,1)}@keyframes mgUspin{from{transform:rotate(-720deg)}}
@media (prefers-reduced-motion:reduce){.uspot.on[data-k=blades]{animation:none}.um,.uall,.uwrap .uspot{transition:none}}
.ucards{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:12px;align-self:stretch}.ucard{flex:0 1 190px;min-width:150px;border-radius:20px;padding:12px 14px}.ucard .uh{display:flex;align-items:center;gap:8px;font-size:14px;font-weight:600}.ucard .uh i{width:20px;height:20px;border-radius:50%;display:grid;place-items:center;background:var(--c);color:#10240f;font-size:11.5px;font-style:normal;font-weight:700}.ucard>b{display:block;font-family:var(--num);font-size:22px;font-weight:700;margin-top:4px}.ucard .b2{margin-top:6px}.ucard small{display:block;font-size:12.5px;color:var(--label2);margin-top:6px}button.ucard{text-align:left;color:inherit;font:inherit;border:0;cursor:pointer}.ucard .more{display:none;margin-top:2px}.ucard.on .more{display:block}.ucard.on{box-shadow:0 0 0 2px var(--c)}
.scard[role=button]{cursor:pointer}
.big{transition:opacity .2s}.stage.pins:has(.hpop) .big{opacity:0} /* the part's detail takes the figure's place */
.cpart.t-warn{--c:#FFB340}
.htot{display:flex;gap:22px;margin:2px 4px 14px;flex-wrap:wrap}
.htot span{display:flex;flex-direction:column}.htot b{font-family:var(--num);font-size:22px;font-weight:600;letter-spacing:-.01em}.htot small{font-size:12.5px;color:var(--label2)}
.pane .glance{display:block;margin-bottom:18px}
.pane .wk{display:flex;gap:2px;margin:0 0 6px}
.pane .wd{flex:1;width:auto;min-width:44px;height:136px}
.pane .lr{margin-top:6px}
.pane .lr>span{flex-wrap:wrap;white-space:normal;row-gap:0}
.wx{flex:0 1 auto;min-width:0;display:none}.wx:not(:empty){display:block}
.wxb{height:62px;border-radius:31px;display:flex;align-items:center;gap:11px;padding:0 18px 0 9px;max-width:320px;min-width:62px;text-align:left;color:var(--label)}
.wxb .ic{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:color-mix(in srgb,var(--c) 22%,transparent);flex:none}
.wxb .ic svg{width:20px;height:20px;fill:var(--c)}
.wxb .tx{min-width:0}
.wxb b{display:block;font-size:14.5px;font-weight:650;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wxb i{display:block;font-style:normal;font-size:12.5px;color:var(--label2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dock.tight .wxb .tx{display:none}.dock.tight .wxb{padding:0 9px}.screen:not(.phone) .dock.tight .start{width:200px}.dock.tight .dmode{min-width:240px}
.rbubh{position:absolute;inset:0;pointer-events:none;z-index:9}.rbubh .rbub{pointer-events:auto;position:absolute}
.setb{display:none}
.screen:not(.phone) .ready{display:none}
.hchips.left{justify-content:flex-start}
/* phone */
.phone .scard{padding:4px 6px}.phone .scard::before,.phone .scard::after{display:none}
.phone .scard .k{font-size:11px}.phone .scard .v{font-size:21px}.phone .scard .v small{font-size:12.5px}.phone .scard .s{display:none}.phone .scard .b2{margin-top:6px;height:4px}
.phone .stage{border-radius:0}
.phone .setb{display:grid}
.phone .first>.quick{position:absolute;z-index:3}
.phone:not(.pt-map) .garden{display:none}
.phone.pt-map .stage,.phone.pt-map .lcol,.phone.pt-map .hchips,.phone.pt-map .dock,.phone.pt-map .first>.quick{display:none}
.phone:not(.pt-mow):not(.pt-map) .main{display:block;left:8px;right:8px;top:8px;bottom:92px;border-radius:30px;padding:14px}
.phone:not(.pt-mow):not(.pt-map) .state,.phone:not(.pt-mow):not(.pt-map) .stage,.phone:not(.pt-mow):not(.pt-map) .lcol,.phone:not(.pt-mow):not(.pt-map) .hchips,.phone:not(.pt-mow):not(.pt-map) .dock,.phone:not(.pt-mow):not(.pt-map) .garden,.phone:not(.pt-mow):not(.pt-map) .first>.quick{display:none}
.phone .tabbar .tab{min-width:0}
.phone .big b{font-size:calc(105px*var(--hs))}.phone .big span{display:none}
.phone .rbtn{width:52px;height:52px}
.phone .first>.quick .zrow{flex-wrap:nowrap}.phone .first>.quick .zseg{flex:none}.phone .first>.quick .zseg button{flex:none;padding:0 9px}.phone .first>.quick .zgo{flex:1 1 0;font-size:15px;padding:0 12px}.phone .first>.quick .zgo span{white-space:normal;line-height:1.15;text-align:center;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.main.slim .zgo{padding:0 10px;gap:6px;font-size:15px}.main.slim .zgo svg{display:none}.main.slim .zseg button{padding:0 10px}
/* a foldable's open screen held sideways */
.screen.duo .state h1{font-size:40px}.screen.duo .state p{font-size:14.5px;margin-top:4px}.screen.duo .state .eyebrow{font-size:12px}
.screen.duo .lcol,.screen.duo .hchips{flex-flow:row wrap;justify-content:center;align-items:center;gap:5px 6px}
.screen.duo .scard,.screen.duo .hc{display:flex;flex:none;align-items:center;gap:6px;min-height:32px;padding:0 12px;border-radius:18px;font-size:13px}
.screen.duo .scard .k{font-size:13px;letter-spacing:0;text-transform:none;font-weight:600;color:var(--label)}
.screen.duo .scard .v{margin:0;font-size:13px;letter-spacing:0;line-height:1.3}.screen.duo .scard .v small{font-size:12.5px;margin-left:3px}
.screen.duo .scard .s,.screen.duo .scard .b2,.screen.duo .scard[data-k=garden],.screen.duo .nobat .scard[data-k=bat]{display:none}
.screen.duo .scard .k::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c,var(--green));margin-right:8px;vertical-align:1px}
.screen.duo .hc svg{width:15px;height:15px}
.screen.duo .ptabs{height:46px}.screen.duo .ptabs button{font-size:13.5px;height:100%;min-height:0;padding-top:0;padding-bottom:0}.screen.duo .main .pane{top:80px}
.screen.duo .dock{padding:12px 16px;gap:10px 16px;flex-wrap:nowrap}.screen.duo .dock .start{height:56px;width:200px}.screen.duo.cmdoff .dock .start{width:272px}
.screen.duo .hgt{flex:1 1 150px}.screen.duo .dmode{flex:1 0 auto;min-width:0}.screen.duo .dmode .seg button{padding:0 8px;font-size:13.5px}.screen.duo .hh{gap:6px;font-size:13px}.screen.duo .dmode:not(:has(button+button)){display:none}
.screen.duo .wxb .tx{display:none}.screen.duo .wxb{height:56px;min-width:56px;padding:0 6px}
.screen.duo .ochips{gap:7px}.screen.duo .ochip{min-height:36px;padding:0 13px 0 11px;font-size:13px;gap:7px}
.screen.duo.tab-care .scard[data-k=blades],.screen.duo.tab-care .rsen,.screen.duo.tab-care .hchips{display:none}
.screen.duo.solo .sec.live,.screen.duo.solo .sec.zs,.screen.duo.solo .zhost{display:none}
/* cover: the folded iPhone Duo's outer screen held upright. iOS keeps its lens and clock in the top right corner (--sar wide, 152 px high);
   everything runs the full width, only that corner is kept free */
.cover .first,.cover .scrim{right:0}
.cover .state{left:22px;top:16px;right:calc(var(--sar,0px) + 2px);padding:0;border-radius:0}.cover .state::before,.cover .state::after{display:none} /* Apple's default text sizes: Large Title 34, Headline 17, Subhead 15, Footnote 13, Caption 12 and 11; no glass around plain text */
.cover .state h1{font-size:40px;line-height:46px;letter-spacing:-.02em;margin:0}
.cover .state p{font-size:15px;line-height:20px;margin-top:1px}
/* the Map: the garden is the screen; the title stands on the grass, the side column holds the buttons, a light patch keeps the clock readable */
.cover .zl.cur{visibility:hidden} /* the zone being mowed: the title names it, its lawn is outlined, and the name would cover the mower's progress */
.cover.phone .garden{border-radius:0}.cover .garden::before{content:"";position:absolute;left:0;top:0;width:300px;height:130px;z-index:1;pointer-events:none;background:radial-gradient(ellipse at 0 0,rgba(4,14,6,.42),transparent 72%)}.cover .garden::after{content:"";position:absolute;right:0;top:0;width:240px;height:300px;pointer-events:none;background:radial-gradient(ellipse 170px 190px at calc(100% - 24px) 92px,rgb(var(--sun)/.9) 18%,rgb(var(--sun)/.72) 38%,rgb(var(--sun)/.3) 66%,rgb(var(--sun)/0));--sun:8 14 8}.cover.day .garden::after{--sun:240 246 226}
.cover.pt-map .state,.cover.pt-map .state h1,.cover.pt-map .state p{color:#fff}.cover.pt-map .state h1 .ttl.err{color:#ffb3ab}.cover.pt-map .state{--label:#fff;--label2:rgba(255,255,255,.92);text-shadow:0 1px 2px rgba(0,0,0,.5),0 2px 14px rgba(0,0,0,.45)}.cover.pt-map .state.side{right:auto;width:184px}
.cover .mfoot{bottom:84px}.cover .gtop{top:118px;right:calc(var(--sar,0px) + 8px)}
.cover .side .zb{position:absolute;right:9px;bottom:8px;flex-direction:column;gap:12px}
.cover .side .mhint{position:absolute;left:14px;bottom:8px;width:122px;height:auto;padding:0;overflow:visible;white-space:normal;text-align:left;line-height:20px;font-size:15px;color:#fff;text-shadow:0 1px 2px rgba(0,0,0,.5),0 2px 14px rgba(0,0,0,.45)}.cover .side .mhint::before,.cover .side .mhint::after{display:none}
.cover .m3d{bottom:84px}.cover .m3top{right:calc(var(--sar,0px) + 4px)}
.cover .bg .hedge{height:var(--hz,50%);-webkit-mask-image:linear-gradient(#000 82%,transparent);mask-image:linear-gradient(#000 82%,transparent)}
.cover .bg .floor{top:calc(var(--hz,50%) - 24px);-webkit-mask-image:linear-gradient(transparent,#000 14%);mask-image:linear-gradient(transparent,#000 14%)}
/* secondary buttons in a column under the clock, where the Duo keeps them: a 48 px disc over its name */
.cover .hchips{width:84px;gap:14px}
.cover .hchips .hc{flex-direction:column;justify-content:flex-start;gap:5px;width:100%;min-height:66px;padding:0;font-size:12px;line-height:16px;text-align:center;border-radius:24px}
.cover .hchips .hc::before,.cover .hchips .hc::after{inset:0 auto auto 18px;width:48px;height:48px;border-radius:50%}
.cover .hchips .hc svg{width:21px;height:21px;margin:13.5px 0}
.cover .hchips .hc b{margin:-5px 0 0}
.cover .hchips .hc.on{box-shadow:none}.cover .hchips .hc.on::after{padding:2px;background:#5CF08A}.cover.day .hchips .hc.on::after{background:#1b7431}
/* the figures: what the ring and the title already say stays out; alone, the blades take one line */
.cover .lcol{gap:0}.cover .scard[data-k=garden],.cover .nobat .scard[data-k=bat]{display:none}
.cover .scard{padding:0 12px}.cover .scard .k{font-size:12px;line-height:16px;letter-spacing:0;text-transform:none}.cover .scard .v{font-size:20px;line-height:25px;margin:0}.cover .scard .v small{font-size:13px}.cover .scard .b2{margin-top:4px}
.cover .nobat:not(:has([data-k=mowed])) .scard[data-k=blades]{display:flex;align-items:center;gap:12px;height:28px}
.cover .nobat:not(:has([data-k=mowed])) .scard[data-k=blades] .k{font-size:15px;line-height:20px;overflow:visible}.cover .nobat:not(:has([data-k=mowed])) .scard[data-k=blades] .v{order:3;font-size:15px;line-height:20px;overflow:visible}.cover .nobat:not(:has([data-k=mowed])) .scard[data-k=blades] .b2{flex:1;margin:0}
/* the controls in one sheet of glass, the cutting height on one line: name, track, value */
.cover .dock{bottom:84px;border-radius:34px}
.cover .start{height:52px;padding-left:7px}.cover .start .orb{width:38px;height:38px}.cover .start b{font-size:17px;line-height:20px}.cover .start small{font-size:13px;line-height:17px;margin:0}
.cover .rbtn{width:52px;height:52px}
.cover .hgt{flex-direction:row;align-items:center;gap:14px;padding:0 6px}.cover .hh{display:contents;font-size:15px}.cover .hh b{order:3;font-size:15px}.cover .hr{flex:1;min-width:0}
.cover .tabbar{bottom:12px;height:62px}
/* a page: its title at the very top, its content right under it; the scrolling edge and the clock's corner fade, nothing is cut across */
.cover .phead{height:58px;padding-right:var(--sar,0px)}
.cover .ptitle{font-size:40px;line-height:46px;padding:8px 0 0 20px}
.cover.phone.phone.phone.phone .main{left:12px;right:12px;bottom:84px;padding:0}
.cover .pane{top:58px;left:0;right:0;bottom:0;padding:8px 14px 18px;--ft:0px;--fb:0px;
  -webkit-mask-image:linear-gradient(180deg,transparent 0,#000 var(--ft),#000 calc(100% - var(--fb)),transparent 100%),radial-gradient(ellipse 84px 112px at 100% 22px,transparent 78%,#000);-webkit-mask-composite:source-in;
  mask-image:linear-gradient(180deg,transparent 0,#000 var(--ft),#000 calc(100% - var(--fb)),transparent 100%),radial-gradient(ellipse 84px 112px at 100% 22px,transparent 78%,#000);mask-composite:intersect}
.cover .pane.ft{--ft:44px}.cover .pane.fb{--fb:52px}
.cover .uwrap{height:352px}.cover .under{margin-top:0}.cover .pane.schedule{padding-bottom:10px}.cover .today{margin-bottom:8px}
.cover .pane>.sec:first-child,.cover .pane>.sec:first-child+*>:first-child{margin-right:62px} /* beside the clock */
.cover .ucard .more{display:block}
/* folded Duo: tab bar shaped and glazed like the iOS Dock (continuous corners, 26 on a 66 bar; concentric selection; Dock glass, darker at night for the OLED) */
.cover{--dk-r:26px;--dk-fill:rgba(255,255,255,.24);--dk-blur:blur(50px);
  --dk-sh:inset 0 1px .5px rgba(255,255,255,.55),inset 0 0 0 1px rgba(255,255,255,.14),inset 0 0 16px rgba(255,255,255,.09),0 0 0 .5px rgba(0,0,0,.18),0 10px 30px rgba(0,0,0,.2);
  --dk-rim:linear-gradient(155deg,rgba(255,255,255,.75),rgba(255,255,255,.14) 38%,rgba(255,255,255,.05) 62%,rgba(255,255,255,.38))}
.cover:not(.day){--dk-fill:rgba(0,0,0,.3)}
/* only the background shows through the tab bar: plain blur, no tint, no saturation, no lens */
/* folded column: no lens refraction and a centred soft shadow, so no crescent under the round buttons */
.cover .stacts .cap::before,.cover .stacts>button::before,.cover .hchips .hc::before{background:var(--g-fill)!important;-webkit-backdrop-filter:blur(16px) saturate(1.9) brightness(1.08)!important;backdrop-filter:blur(16px) saturate(1.9) brightness(1.08)!important;box-shadow:inset 0 0 0 .5px rgba(255,255,255,.7),inset 0 1px 0 rgba(255,255,255,.75),0 4px 14px rgba(0,0,0,.14)!important}
.cover:not(.day) .stacts .cap::before,.cover:not(.day) .stacts>button::before,.cover:not(.day) .hchips .hc::before{box-shadow:inset 0 0 0 .5px rgba(255,255,255,.34),inset 0 1px 0 rgba(255,255,255,.4),0 4px 16px rgba(0,0,0,.45)!important}
/* robot name above the state, like an eyebrow over a large title */
.cover .state .eyebrow{display:block;font-size:13px;line-height:16px;font-weight:600;letter-spacing:.01em;text-transform:none;color:var(--label2);margin:0}
.cover .tabbar{height:66px;padding:5px}
.cover .tabbar,.cover .tabbar::before,.cover .tabbar::after{border-radius:var(--dk-r)!important}
.cover .tabbar::before{background:var(--dk-fill)!important;-webkit-backdrop-filter:var(--dk-blur)!important;backdrop-filter:var(--dk-blur)!important;box-shadow:var(--dk-sh)!important}
.cover .tabbar::after{background:var(--dk-rim)!important}
.cover .tablens,.cover .tablens::before,.cover .tabbar .well{border-radius:calc(var(--dk-r) - 5px)!important}
/* folded Duo: Liquid Glass, clear and bright; OLED: black-based tints at night (no grey), more colour and contrast behind the glass */
@media (prefers-reduced-transparency:no-preference){
.screen:is(.cover,.duo){--g-fill:linear-gradient(180deg,rgba(255,255,255,.2),rgba(255,255,255,.07) 55%),linear-gradient(rgba(255,255,255,.04),rgba(255,255,255,.04));--g-filter:blur(14px) saturate(1.5) brightness(1.18);--r-filter:blur(14px) saturate(1.5) brightness(1.18);
  --g-rim:linear-gradient(135deg,rgba(255,255,255,.8) 0%,rgba(255,255,255,.22) 22%,rgba(255,255,255,.08) 50%,rgba(255,255,255,.22) 78%,rgba(255,255,255,.6) 100%);
  --g-shadow:inset 0 0 14px rgba(255,255,255,.08),0 1px 2px rgba(0,0,0,.2),0 10px 28px -8px rgba(0,0,0,.45);
  --p-fill:linear-gradient(180deg,rgba(255,255,255,.14),rgba(255,255,255,.04) 45%),linear-gradient(rgba(255,255,255,.03),rgba(255,255,255,.03));--p-filter:blur(30px) saturate(1.5) brightness(1.14);
  --fill:rgba(255,255,255,.1);--well-fill:rgba(255,255,255,.1);--fill-on:rgba(255,255,255,.26);--sep:rgba(255,255,255,.16);--txtsh:0 1px 3px rgba(0,0,0,.6);--label2:rgba(255,255,255,.86)}
.screen:is(.cover,.duo).day{--g-fill:linear-gradient(180deg,rgba(255,255,255,.5),rgba(255,255,255,.18) 55%),linear-gradient(rgba(255,255,255,.14),rgba(255,255,255,.14));--g-filter:blur(14px) saturate(1.9) brightness(1.08);--r-filter:blur(14px) saturate(1.9) brightness(1.08);
  --g-rim:linear-gradient(135deg,rgba(255,255,255,1) 0%,rgba(255,255,255,.45) 22%,rgba(255,255,255,.2) 50%,rgba(255,255,255,.45) 78%,rgba(255,255,255,.9) 100%);
  --g-shadow:inset 0 0 14px rgba(255,255,255,.35),0 1px 2px rgba(50,45,40,.08),0 10px 28px -8px rgba(50,45,40,.2);
  --p-fill:linear-gradient(180deg,rgba(255,255,255,.4),rgba(255,255,255,.1) 45%),linear-gradient(rgba(255,255,255,.2),rgba(255,255,255,.2));--p-filter:blur(30px) saturate(1.9) brightness(1.08);
  --fill:rgba(255,255,255,.4);--well-fill:rgba(255,255,255,.38);--fill-on:#fff;--sep:rgba(30,30,36,.1);--txtsh:none;--label2:rgba(22,24,29,.76)}
.screen:is(.cover,.duo) .room,.screen:is(.cover,.duo) .bg{filter:saturate(1.22) contrast(1.05)}
.screen:is(.cover,.duo):not(.day) .room,.screen:is(.cover,.duo):not(.day) .bg{filter:brightness(.62) contrast(1.25) saturate(1.5)} /* OLED: near-black room, the lit machine and the colours pop */
}
@supports (corner-shape:squircle){.cover .tabbar,.cover .tabbar::before,.cover .tabbar::after,.cover .tablens,.cover .tablens::before,.cover .tabbar .well{corner-shape:superellipse(1.6)}}
`;

const ICON = {
  play: '<path d="M6 3.6c0-.9 1-1.4 1.7-.9l9 6.4c.6.4.6 1.4 0 1.8l-9 6.4c-.7.5-1.7 0-1.7-.9z"/>',
  pause: '<rect x="4.5" y="3.5" width="3.8" height="13" rx="1.3"/><rect x="11.7" y="3.5" width="3.8" height="13" rx="1.3"/>',
  home: '<path d="M9.2 2.3a1.2 1.2 0 0 1 1.6 0l7 6.2c.5.5.2 1.3-.5 1.3H16v6.4c0 .7-.5 1.2-1.2 1.2h-2.9v-4.6H8.1v4.6H5.2c-.7 0-1.2-.5-1.2-1.2V9.8H2.7c-.7 0-1-.8-.5-1.3z"/>',
  close: '<path d="M5.3 5.3a1 1 0 0 1 1.4 0L10 8.6l3.3-3.3a1 1 0 1 1 1.4 1.4L11.4 10l3.3 3.3a1 1 0 0 1-1.4 1.4L10 11.4l-3.3 3.3a1 1 0 0 1-1.4-1.4L8.6 10 5.3 6.7a1 1 0 0 1 0-1.4z"/>',
  lock: '<path d="M10 2a4 4 0 0 1 4 4v2h.6c.9 0 1.6.7 1.6 1.6v6.8c0 .9-.7 1.6-1.6 1.6H5.4c-.9 0-1.6-.7-1.6-1.6V9.6C3.8 8.7 4.5 8 5.4 8H6V6a4 4 0 0 1 4-4zm0 1.8A2.2 2.2 0 0 0 7.8 6v2h4.4V6A2.2 2.2 0 0 0 10 3.8z"/>',
  leaf: '<path d="M20.5 3.5c.3 6.8-1.7 11.6-5.6 13.9-2.6 1.5-5.7 1.6-8.2.6l-2.4 2.4a1 1 0 0 1-1.4-1.4l2.4-2.4c-1-2.5-.9-5.6.6-8.2C8.2 4.5 13 2.5 19.8 2.8c.4 0 .7.3.7.7zM8.8 15.2l5.6-5.6a1 1 0 0 0-1.4-1.4l-5.6 5.6a1 1 0 0 0 1.4 1.4z"/>',
  gear: '<path d="M10.3 1.8h3.4l.5 2.7c.6.2 1.2.5 1.7.9l2.6-.9 1.7 2.9-2.1 1.8a7 7 0 0 1 0 1.9l2.1 1.8-1.7 2.9-2.6-.9c-.5.4-1.1.7-1.7.9l-.5 2.7h-3.4l-.5-2.7c-.6-.2-1.2-.5-1.7-.9l-2.6.9-1.7-2.9 2.1-1.8a7 7 0 0 1 0-1.9L3.8 7.4l1.7-2.9 2.6.9c.5-.4 1.1-.7 1.7-.9zM12 8.7a3.3 3.3 0 1 0 0 6.6 3.3 3.3 0 0 0 0-6.6z" fill-rule="evenodd"/>',
  cal: '<path d="M7 1.8c.6 0 1 .4 1 1V4h8V2.8a1 1 0 1 1 2 0V4h.8C20 4 21 5 21 6.2v12.6c0 1.2-1 2.2-2.2 2.2H5.2C4 21 3 20 3 18.8V6.2C3 5 4 4 5.2 4H6V2.8c0-.6.4-1 1-1zM5 9v9.8c0 .1.1.2.2.2h13.6c.1 0 .2-.1.2-.2V9zm2.5 2.5h3v3h-3z"/>',
  info: '<path d="M10 2a8 8 0 1 1 0 16 8 8 0 0 1 0-16zm0 1.8a6.2 6.2 0 1 0 0 12.4 6.2 6.2 0 0 0 0-12.4zM10 8.6c.5 0 .9.4.9.9v4.2a.9.9 0 0 1-1.8 0V9.5c0-.5.4-.9.9-.9zm0-3a1.1 1.1 0 1 1 0 2.2 1.1 1.1 0 0 1 0-2.2z"/>',
  plus: '<path d="M10 3.5c.6 0 1 .4 1 1V9h4.5a1 1 0 1 1 0 2H11v4.5a1 1 0 1 1-2 0V11H4.5a1 1 0 1 1 0-2H9V4.5c0-.6.4-1 1-1z"/>',
  cube: '<path d="M10 1.6c.2 0 .3 0 .5.1l6.6 3.6c.3.2.5.5.5.8v7.8c0 .3-.2.6-.5.8l-6.6 3.6a1 1 0 0 1-1 0l-6.6-3.6a.9.9 0 0 1-.5-.8V6.1c0-.3.2-.6.5-.8l6.6-3.6.5-.1zM4.2 7.6v5.8l4.9 2.7v-5.8L4.2 7.6zm11.6 0-4.9 2.7v5.8l4.9-2.7V7.6zM10 3.5 5.1 6.1 10 8.8l4.9-2.7L10 3.5z"/>',
  minus: '<path d="M4.5 9h11a1 1 0 1 1 0 2h-11a1 1 0 1 1 0-2z"/>',
  fit: '<path d="M3 7V4.2C3 3.5 3.5 3 4.2 3H7a1 1 0 1 1 0 2H5v2a1 1 0 1 1-2 0zm10-4h2.8c.7 0 1.2.5 1.2 1.2V7a1 1 0 1 1-2 0V5h-2a1 1 0 1 1 0-2zM3 13a1 1 0 1 1 2 0v2h2a1 1 0 1 1 0 2H4.2c-.7 0-1.2-.5-1.2-1.2zm14 0v2.8c0 .7-.5 1.2-1.2 1.2H13a1 1 0 1 1 0-2h2v-2a1 1 0 1 1 2 0z"/>',
  wifi: '<path d="M10 14.2a1.6 1.6 0 1 1 0 3.2 1.6 1.6 0 0 1 0-3.2zM6.1 12.1a5.5 5.5 0 0 1 7.8 0 .9.9 0 1 1-1.3 1.3 3.7 3.7 0 0 0-5.2 0 .9.9 0 0 1-1.3-1.3zM3.3 9.3a9.5 9.5 0 0 1 13.4 0 .9.9 0 0 1-1.3 1.3 7.7 7.7 0 0 0-10.8 0 .9.9 0 1 1-1.3-1.3zM.9 6.6a13 13 0 0 1 18.2 0 .9.9 0 1 1-1.3 1.3 11.2 11.2 0 0 0-15.6 0A.9.9 0 0 1 .9 6.6z"/>',
  drop: '<path d="M10 2.2c.3 0 .5.1.7.3 2.3 2.7 5.3 6.3 5.3 9.5a6 6 0 0 1-12 0c0-3.2 3-6.8 5.3-9.5.2-.2.4-.3.7-.3z"/>',
  moon: '<path d="M8.4 2.3a.8.8 0 0 1 .2.9 6.6 6.6 0 0 0 8.2 8.2.8.8 0 0 1 1 1A8 8 0 1 1 7.5 2.1a.8.8 0 0 1 .9.2z"/>',
  snow: '<path d="M10 1.8c.5 0 .9.4.9.9v2.1l1.5-1.5a.9.9 0 1 1 1.3 1.3l-2.8 2.8v1.1l1-.6 1-3.8a.9.9 0 1 1 1.8.5l-.6 2.1 1.8-1a.9.9 0 0 1 .9 1.5l-1.8 1 2.1.6a.9.9 0 1 1-.5 1.8l-3.8-1-1 .6 1 .6 3.8-1a.9.9 0 1 1 .5 1.8l-2.1.6 1.8 1a.9.9 0 0 1-.9 1.5l-1.8-1 .6 2.1a.9.9 0 1 1-1.8.5l-1-3.8-1-.6v1.1l2.8 2.8a.9.9 0 0 1-1.3 1.3l-1.5-1.5v2.1a.9.9 0 0 1-1.8 0v-2.1l-1.5 1.5a.9.9 0 0 1-1.3-1.3l2.8-2.8V11l-1 .6-1 3.8a.9.9 0 1 1-1.8-.5l.6-2.1-1.8 1a.9.9 0 0 1-.9-1.5l1.8-1-2.1-.6a.9.9 0 1 1 .5-1.8l3.8 1 1-.6-1-.6-3.8 1a.9.9 0 1 1-.5-1.8l2.1-.6-1.8-1a.9.9 0 0 1 .9-1.5l1.8 1-.6-2.1a.9.9 0 1 1 1.8-.5l1 3.8 1 .6V7.4L6.3 4.6a.9.9 0 0 1 1.3-1.3l1.5 1.5V2.7c0-.5.4-.9.9-.9z"/>',
  sun: '<path d="M10 5.5a4.5 4.5 0 1 1 0 9 4.5 4.5 0 0 1 0-9zM10 1c.5 0 .9.4.9.9v1.2a.9.9 0 0 1-1.8 0V1.9c0-.5.4-.9.9-.9zm0 15c.5 0 .9.4.9.9v1.2a.9.9 0 0 1-1.8 0v-1.2c0-.5.4-.9.9-.9zM1 10c0-.5.4-.9.9-.9h1.2a.9.9 0 0 1 0 1.8H1.9A.9.9 0 0 1 1 10zm15 0c0-.5.4-.9.9-.9h1.2a.9.9 0 0 1 0 1.8h-1.2a.9.9 0 0 1-.9-.9zM3.6 3.6c.4-.4.9-.4 1.3 0l.8.8a.9.9 0 0 1-1.3 1.3l-.8-.8a.9.9 0 0 1 0-1.3zm10.7 10.7c.4-.4.9-.4 1.3 0l.8.8a.9.9 0 1 1-1.3 1.3l-.8-.8a.9.9 0 0 1 0-1.3zm2.1-10.7c.4.4.4.9 0 1.3l-.8.8a.9.9 0 1 1-1.3-1.3l.8-.8c.4-.4.9-.4 1.3 0zM5.7 14.3c.4.4.4.9 0 1.3l-.8.8a.9.9 0 1 1-1.3-1.3l.8-.8c.4-.4.9-.4 1.3 0z"/>',
  cloud: '<path d="M8.5 4.5a5 5 0 0 1 4.8 3.6A4 4 0 1 1 14.5 16H5.6a3.6 3.6 0 0 1-.7-7.1 5 5 0 0 1 3.6-4.4z"/>',
  alert: '<path d="M8.7 2.8a1.5 1.5 0 0 1 2.6 0l7 12.2c.6 1-.1 2.3-1.3 2.3H3c-1.2 0-1.9-1.3-1.3-2.3zM10 13.2a1.1 1.1 0 1 0 0 2.2 1.1 1.1 0 0 0 0-2.2zm0-6.4c-.5 0-.9.4-.9.9v3.6a.9.9 0 0 0 1.8 0V7.7c0-.5-.4-.9-.9-.9z"/>',
  bolt: '<path d="M11.4 1.6c.4-.5 1.2-.1 1 .5l-1.5 5.6h4.4c.6 0 .9.7.5 1.1l-7.2 9.6c-.4.5-1.2.1-1-.5l1.5-5.6H4.7c-.6 0-.9-.7-.5-1.1z"/>',
  heart: '<path d="M12 21.2c-.3 0-.6-.1-.8-.3C5.6 16.2 2 12.9 2 8.6A5.3 5.3 0 0 1 7.3 3.3c1.9 0 3.6 1 4.7 2.5a5.7 5.7 0 0 1 4.7-2.5A5.3 5.3 0 0 1 22 8.6c0 4.3-3.6 7.6-9.2 12.3-.2.2-.5.3-.8.3z"/>',
};
ICON.clock = '<path d="M10 2a8 8 0 1 1 0 16 8 8 0 0 1 0-16zm0 1.8a6.2 6.2 0 1 0 0 12.4 6.2 6.2 0 0 0 0-12.4zM10 5c.5 0 .9.4.9.9v3.7l2.4 1.5a.9.9 0 1 1-.9 1.5l-2.9-1.8a.9.9 0 0 1-.4-.8V5.9c0-.5.4-.9.9-.9z"/>';
ICON.map = '<path d="M7 3.2l6 2 4-1.5c.5-.2 1 .2 1 .7v10.4c0 .3-.2.6-.5.7L13 17.3l-6-2-4 1.5c-.5.2-1-.2-1-.7V5.7c0-.3.2-.6.5-.7zM7.9 5.4v8.8l4.2 1.4V6.8z"/>';
ICON.bat = '<path d="M4 6h11a2 2 0 0 1 2 2v.6h.6c.5 0 .9.4.9.9v1c0 .5-.4.9-.9.9H17v.6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2zm0 1.6a.4.4 0 0 0-.4.4v4c0 .2.2.4.4.4h11c.2 0 .4-.2.4-.4V8a.4.4 0 0 0-.4-.4zm1 1h9v2.8H5z" fill-rule="evenodd"/>';
ICON.blade = '<path d="M10 8.4a1.6 1.6 0 1 1 0 3.2 1.6 1.6 0 0 1 0-3.2zM10 2c1.2 0 1.8 3 1.2 5.6L10 8.6 8.8 7.6C8.2 5 8.8 2 10 2zm7 12.2c-.6 1-3.5.1-5.5-1.7l-.3-1.6h1.6c2.6.8 4.8 2.3 4.2 3.3zm-14 0c-.6-1 1.6-2.5 4.2-3.3h1.6l-.3 1.6c-2 1.8-4.9 2.7-5.5 1.7z"/>';
ICON.brush = '<path d="M4.5 2.5h11c.6 0 1 .4 1 1v4.2h-13V3.5c0-.6.4-1 1-1zM4 9h1.8v8.5H4zm3.4 0h1.8v8.5H7.4zm3.4 0h1.8v8.5h-1.8zm3.4 0H16v8.5h-1.8z"/>';
ICON.lidar = '<circle cx="10" cy="10" r="2.4"/><path d="M10 3.6a6.4 6.4 0 0 1 6.4 6.4h-1.7A4.7 4.7 0 0 0 10 5.3zM10 1a9 9 0 0 1 9 9h-1.7A7.3 7.3 0 0 0 10 2.7zM3.6 10a6.4 6.4 0 0 0 6.4 6.4v-1.7A4.7 4.7 0 0 1 5.3 10z"/>';
ICON.lift = '<path d="M10 2.2l5.3 5.5h-3.4v5.1H8.1V7.7H4.7zM3.5 15h13v2.3h-13z"/>';
ICON.bell = '<path d="M10 2a1 1 0 0 1 1 1v.7a5.5 5.5 0 0 1 4.5 5.4v3.2l1.4 2.2c.4.6 0 1.5-.8 1.5H3.9c-.8 0-1.2-.9-.8-1.5l1.4-2.2V9.1A5.5 5.5 0 0 1 9 3.7V3a1 1 0 0 1 1-1zM8 17h4a2 2 0 0 1-4 0z"/>';
ICON.edge = '<path d="M3 4.5C3 3.7 3.7 3 4.5 3h11c.8 0 1.5.7 1.5 1.5v11c0 .8-.7 1.5-1.5 1.5h-11c-.8 0-1.5-.7-1.5-1.5zm2 .5v10h10V5zm2 2h6v6H7z" fill-rule="evenodd" opacity=".9"/>';
// ---------- 3D map: a binary PCD point cloud (the vendor app's 3D map file), drawn with plain WebGL points ----------
const PCD_MAX = 4e6; // points; a bigger file is refused rather than allocated
function parsePCD(buf) {
  const u8 = new Uint8Array(buf), head = new TextDecoder("latin1").decode(u8.subarray(0, Math.min(4096, u8.length)));
  const at = head.search(/^DATA /m), nl = at < 0 ? -1 : head.indexOf("\n", at); if (nl < 0) throw new Error("pcd: no header");
  const H = {}; for (const l of head.slice(0, nl).split("\n")) { const [k, ...v] = l.trim().split(/\s+/); if (k && k[0] !== "#") H[k] = v; }
  if (!H.DATA || H.DATA[0] !== "binary" || !H.FIELDS || !H.SIZE) throw new Error("pcd: binary PCD only");
  const F = H.FIELDS, S = H.SIZE.map(Number), C = (H.COUNT || F.map(() => "1")).map(Number), n = +(H.POINTS || H.WIDTH || [0])[0];
  const off = {}; let stride = 0; F.forEach((f, i) => { off[f] = stride; stride += S[i] * C[i]; });
  if (!["x", "y", "z"].every((k) => k in off && S[F.indexOf(k)] === 4) || !(n > 0) || n > PCD_MAX || nl + 1 + n * stride > buf.byteLength) throw new Error("pcd: unexpected layout");
  const dv = new DataView(buf, nl + 1), pos = new Float32Array(n * 3), c = off.rgb ?? off.rgba, col = c == null ? null : new Uint8Array(n * 3);
  for (let i = 0, o = 0; i < n; i++, o += stride) {
    pos[i * 3] = dv.getFloat32(o + off.x, true); pos[i * 3 + 1] = dv.getFloat32(o + off.y, true); pos[i * 3 + 2] = dv.getFloat32(o + off.z, true);
    if (col) { const v = dv.getUint32(o + c, true); col[i * 3] = v >> 16 & 255; col[i * 3 + 1] = v >> 8 & 255; col[i * 3 + 2] = v & 255; }
  }
  return { n, pos, col };
}
const med = (a) => { const s = Float32Array.from(a).sort(); return s.length ? s[s.length >> 1] : 0; };
// An orbit view around the lawn: drag turns it, pinch or the wheel zooms, a double tap or Home resets. Draws only when something moved.
function pointView(cv) {
  const gl = cv.getContext("webgl", { antialias: false, alpha: false, preserveDrawingBuffer: true }); if (!gl) return null;
  const sh = (ty, src) => { const s = gl.createShader(ty); gl.shaderSource(s, src); gl.compileShader(s); return s; }, pr = gl.createProgram();
  gl.attachShader(pr, sh(gl.VERTEX_SHADER, "attribute vec3 a;attribute vec3 c;uniform mat4 m;uniform float s,x;varying vec3 v;void main(){gl_Position=m*vec4(a,1.);gl_PointSize=clamp(s/gl_Position.w,1.,x);v=c;}"));
  gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, "precision mediump float;varying vec3 v;void main(){gl_FragColor=vec4(v,1.);}"));
  gl.linkProgram(pr); gl.useProgram(pr); gl.enable(gl.DEPTH_TEST); gl.clearColor(.016, .027, .04, 1);
  const A = gl.getAttribLocation(pr, "a"), Cl = gl.getAttribLocation(pr, "c"), U = gl.getUniformLocation(pr, "m"), Us = gl.getUniformLocation(pr, "s"), Ux = gl.getUniformLocation(pr, "x");
  const bp = gl.createBuffer(), bc = gl.createBuffer(), still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let n = 0, R = 10, cam = null, home = null, raf = 0, spin = !still, on = false;
  const V = {
    set(d) { // recentred on the lawn (median of the low points) so float precision holds; colours from the file, else by height
      const { pos } = d, low = []; for (let i = 2; i < pos.length; i += 3) low.push(pos[i]);
      const zg = med(low.filter((z, i) => i % 5 === 0)), xs = [], ys = [];
      for (let i = 0; i < pos.length; i += 15) if (pos[i + 2] < zg + 1) { xs.push(pos[i]); ys.push(pos[i + 1]); }
      const cx = med(xs), cy = med(ys), p = new Float32Array(pos.length), r = [];
      for (let i = 0; i < pos.length; i += 3) { p[i] = pos[i] - cx; p[i + 1] = pos[i + 1] - cy; p[i + 2] = pos[i + 2] - zg; if (i % 30 === 0) r.push(Math.hypot(p[i], p[i + 1])); }
      r.sort((a, b) => a - b); R = Math.max(2, r[Math.floor(r.length * .6)] || 10);
      let col = d.col; if (!col) { col = new Uint8Array(pos.length); for (let i = 0; i < pos.length; i += 3) { const k = Math.max(0, Math.min(1, p[i + 2] / 8)); col[i] = 255 * k; col[i + 1] = 255 * (1 - k); col[i + 2] = 120; } }
      gl.bindBuffer(gl.ARRAY_BUFFER, bp); gl.bufferData(gl.ARRAY_BUFFER, p, gl.STATIC_DRAW); gl.enableVertexAttribArray(A); gl.vertexAttribPointer(A, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, bc); gl.bufferData(gl.ARRAY_BUFFER, col, gl.STATIC_DRAW); gl.enableVertexAttribArray(Cl); gl.vertexAttribPointer(Cl, 3, gl.UNSIGNED_BYTE, true, 0, 0);
      n = d.n; home = { yaw: -Math.PI / 2, pitch: 1.0, d: R * 3.2 }; cam = { ...home }; V.kick(); // high and far: no tree between the camera and the lawn while it turns
    },
    get ready() { return n > 0; },
    view() { return cam && { ...cam }; },
    reset() { if (home) { cam = { ...home }; V.kick(); } },
    turn(dy, dp) { if (!cam) return; spin = false; cam.yaw += dy; cam.pitch = Math.max(.08, Math.min(1.52, cam.pitch + dp)); V.kick(); },
    zoom(f) { if (!cam) return; spin = false; cam.d = Math.max(R * .25, Math.min(R * 8, cam.d * f)); V.kick(); },
    show() { on = true; V.kick(); },
    stop() { on = false; cancelAnimationFrame(raf); raf = 0; },
    kick() { if (on && !raf) raf = requestAnimationFrame(frame); },
  };
  function frame() {
    raf = 0; if (!on || !cam) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1), w = Math.round(cv.clientWidth * dpr), h = Math.round(cv.clientHeight * dpr); if (!w || !h) return;
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    if (spin) cam.yaw += .0016;
    const { yaw, pitch, d } = cam, e = [d * Math.cos(pitch) * Math.cos(yaw), d * Math.cos(pitch) * Math.sin(yaw), d * Math.sin(pitch)];
    // view (look at the origin, z up) times a perspective of 50 degrees
    const f = [-e[0] / d, -e[1] / d, -e[2] / d], sl = Math.hypot(f[1], f[0]) || 1, s = [f[1] / sl, -f[0] / sl, 0], u = [s[1] * f[2] - s[2] * f[1], s[2] * f[0] - s[0] * f[2], s[0] * f[1] - s[1] * f[0]];
    const ft = 1 / Math.tan(25 * Math.PI / 180), near = d * .02, far = d * 12, nf = 1 / (near - far), a = h / w;
    const dot = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2], tx = -dot(s, e), ty = -dot(u, e), tz = dot(f, e);
    const m = new Float32Array([ft * a * s[0], ft * u[0], (far + near) * nf * -f[0], f[0], ft * a * s[1], ft * u[1], (far + near) * nf * -f[1], f[1], ft * a * s[2], ft * u[2], (far + near) * nf * -f[2], f[2],
      ft * a * tx, ft * ty, (far + near) * nf * tz + 2 * far * near * nf, -tz]);
    gl.viewport(0, 0, w, h); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniformMatrix4fv(U, false, m); gl.uniform1f(Us, 1.8 * dpr * d); gl.uniform1f(Ux, 6 * dpr); if (n) gl.drawArrays(gl.POINTS, 0, n);
    if (spin) V.kick();
  }
  // gestures stay inside the overlay: the garden's own pan and zoom must not see them
  const pts = new Map(); let pinch = 0, lastTap = 0;
  const stopEv = (ev) => ev.stopPropagation();
  cv.addEventListener("pointerdown", (ev) => { stopEv(ev); cv.setPointerCapture && cv.setPointerCapture(ev.pointerId); pts.set(ev.pointerId, [ev.clientX, ev.clientY]); pinch = 0;
    if (pts.size === 1) { const now = performance.now(); if (now - lastTap < 300) V.reset(); lastTap = now; } });
  cv.addEventListener("pointermove", (ev) => { stopEv(ev); const o = pts.get(ev.pointerId); if (!o) return; const p = [ev.clientX, ev.clientY];
    if (pts.size === 1) V.turn(-(p[0] - o[0]) * .008, (p[1] - o[1]) * .006);
    pts.set(ev.pointerId, p);
    if (pts.size === 2) { const [q, r] = [...pts.values()], dd = Math.hypot(q[0] - r[0], q[1] - r[1]); if (pinch) V.zoom(pinch / dd); pinch = dd; } });
  const up = (ev) => { stopEv(ev); pts.delete(ev.pointerId); pinch = 0; };
  cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
  cv.addEventListener("wheel", (ev) => { ev.preventDefault(); stopEv(ev); V.zoom(Math.exp(Math.max(-1, Math.min(1, ev.deltaY * .002)))); }, { passive: false });
  cv.addEventListener("keydown", (ev) => { const k = { ArrowLeft: [.12, 0], ArrowRight: [-.12, 0], ArrowUp: [0, -.08], ArrowDown: [0, .08] }[ev.key];
    if (k) V.turn(...k); else if (ev.key === "+" || ev.key === "=") V.zoom(.85); else if (ev.key === "-") V.zoom(1.18); else if (ev.key === "Home") V.reset(); else return; ev.preventDefault(); });
  return V;
}
const svg = (k, vb = 20, st = "") => `<svg class="g" viewBox="0 0 ${vb} ${vb}"${st ? ` style="${st}"` : ""} aria-hidden="true">${ICON[k]}</svg>`;
const BAD = new Set(["unavailable", "unknown", "", undefined, null]);
const nice = (n) => { n = String(n ?? "").replace(/_/g, " "); return n ? n.charAt(0).toUpperCase() + n.slice(1) : ""; };
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// key: [domain, suffix candidates]; the add-on 0.3 names first, then the 0.1 names; the first that exists wins
const ENT = {
  online: ["binary_sensor", "online"], map_items: ["sensor", "map_items"], schedule: ["sensor", "schedules_on", "schedule"], history: ["sensor", "last_task", "history"],
  battery: ["sensor", "battery"], status: ["sensor", "status"], error_code: ["sensor", "error_code"], problem: ["sensor", "error"], charging_state: ["sensor", "charging_state"],
  task: ["sensor", "task"], wifi_signal: ["sensor", "wi_fi_signal", "wifi_signal"], remaining_time: ["sensor", "remaining_time"], firmware: ["sensor", "firmware"], position: ["sensor", "position"],
  progress: ["sensor", "task_progress", "progress"], mowed_area: ["sensor", "mowed_area"], current_zone: ["sensor", "current_zone"],
  blades_left: ["sensor", "blades_life", "blades_left"], cleaning_brush_left: ["sensor", "station_brush_life", "cleaning_brush_left"], maintenance_left: ["sensor", "maintenance_life", "maintenance_left"],
  total_area: ["sensor", "total_mowed_area"], total_time: ["sensor", "total_mowing_time"], total_tasks: ["sensor", "total_tasks"], direction: ["sensor", "mowing_direction"],
  a_cold: ["binary_sensor", "charging_paused_battery_too_cold"], a_low: ["binary_sensor", "battery_low"], a_drop: ["binary_sensor", "battery_dropping_fast"],
  a_away: ["binary_sensor", "offline_away_from_the_station"], a_maint: ["binary_sensor", "maintenance_due"], rain_hold: ["binary_sensor", "rain_hold"],
};
// settings that live on the hero and its chips, not in the Settings list
const XSET = [["edge", "edge_mowing", "edge_mowing_after_a_task"], ["obstacle", "obstacle_avoidance", "lidar_obstacle_avoidance"], ["lift", "lift_alarm"], ["child", "child_lock"], ["lights", "lights"], ["recharge", "recharge_at", "return_to_charge_at"], ["resume_at", "resume_at", "resume_mowing_at"]];
const ALERTS = [["a_cold", "al_cold", "red"], ["a_drop", "al_drop", "red"], ["a_away", "al_away", "red"], ["a_low", "al_low", "amber"], ["a_maint", "al_maint", "amber"]];
const WX = { "clear-night": "clear", cloudy: "cloudy", fog: "fog", hail: "hail", lightning: "storm", "lightning-rainy": "storm", partlycloudy: "partly", pouring: "pouring", rainy: "rainy", snowy: "snowy", "snowy-rainy": "sleet", sunny: "sunny", windy: "windy", "windy-variant": "windy", exceptional: "odd" };
// the rest of the mower's own settings, as the add-on 0.5+ names them; a row only when the entity exists
const MORE = [["rain_delay", "rain_delay"], ["dnd_win", "do_not_disturb_window"], ["dirmode", "mowing_direction"], ["angle", "mowing_angle"], ["turning", "turning_method"], ["slow", "low_speed_at_night"], ["slow_win", "low_speed_window"],
  ["obs_h", "lowest_obstacle_avoided"], ["obs_d", "obstacle_distance"], ["edge_av", "obstacle_avoidance_on_edges"], ["path_av", "obstacle_avoidance_on_paths"], ["safe_edge", "safe_edge_mowing"], ["bp", "continue_from_the_stop_point"], ["nav", "navigation_path"],
  ["idle_home", "back_to_the_station_when_idle"], ["chg", "custom_charging_window"], ["chg_win", "charging_window"], ["volume", "volume"], ["v_reg", "regular_voice_prompts"], ["v_work", "work_status_voice_prompts"], ["v_special", "special_status_voice_prompts"], ["v_err", "error_voice_prompts"], ["voice_lang", "voice_language"], ["text_lang", "text_language"]];
const GROUPS = [["grp_beh", ["rain", "rain_delay", "dnd", "dnd_win", "frost", "height", "mode", "dirmode", "angle", "turning", "slow", "slow_win"]], ["grp_safe", ["obstacle", "obs_h", "obs_d", "edge_av", "path_av", "lift", "child"]],
  ["grp_robot", ["edge", "safe_edge", "bp", "nav", "idle_home", "recharge", "resume_at", "chg", "chg_win"]], ["grp_snd", ["volume", "v_reg", "v_work", "v_special", "v_err", "voice_lang", "text_lang"]]];
const STEP = { volume: 10, angle: 15 }; // the entity's own step of 1 would take a hundred taps
const ACTS = [["clear", "clear_error"], ["stopret", "stop_returning"], ["sync", "sync_clock_and_time_zone"], ["make3d", "make_3d_map"]]; // add-on buttons
const DAY_L = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
const CUT_MM = 220; // the A1 Pro cuts a 22 cm lane
const SET = [["rain", "rain_protection"], ["dnd", "dnd", "do_not_disturb"], ["frost", "frost_protection"], ["height", "cutting_height"], ["mode", "mowing_mode"]];
// the hero: a clean photo, the ring and its ground (hero_style and hero_glows are accepted and ignored since 0.5.1). Part shapes are polygons in percent of the picture,
// for the bundled one here; a card config gives its own photo's (hero_parts); hero_ground is the ellipse on the grass under the mower, percent of the photo box
const HERO_PARTS = { stop: [[50.3, 22.6], [53, 21.4], [56.6, 21.6], [58.6, 23.8], [56.6, 26], [53, 26.5], [50.3, 25.3]], lid: [[75, 12], [95, 12], [96, 17], [75, 17.5]],
  nose: [[23.5, 33], [30, 34.5], [40, 36], [49, 35], [50, 38.5], [40, 41], [30, 40.5], [23.5, 38]], shell: [[11, 55], [40, 58], [66, 60], [66, 63], [40, 61.5], [11, 58.5]],
  skirt: [[11, 62], [40, 66], [66, 66], [66, 71], [40, 72], [12, 68]] };
const HERO_GROUND = [50, 90, 50, 14];
const PART_OF = { bat: "shell", blades: "skirt", brush: "brush", wifi: "lid", rain: "lid", lidar: "nose", lift: "stop", child: "stop" };
const UNDER_AT = { blades: [50, 55], wheels: [21, 80] };
const PHOTO_CFG = [["hero_image", "hero"], ["map_robot_image", "mower-v2"], ["underside_image", "underside"]]; // hero_station_image is still accepted, and ignored: the hero is always the mower on its station
const CARE = [["blades", "blades_left"], ["brush", "cleaning_brush_left"], ["maint", "maintenance_left"]];
const SIDE = 124; // folded Duo: the column beside an upright lawn, for the title
const DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const LIFE_H = { blades_left: 100, cleaning_brush_left: 500 }; // full lives in hours, from the add-on's settings.CONSUMABLES (6000 and 30000 min)
const CHECK_H = 60; // the robot check comes round every 60 h (maintenance, 3600 min, same source)
const FROST_C = 3; // assumption: neither the add-on nor the mower states the frost threshold; 3 °C is a common robot-mower default
const WET = new Set(["rainy", "pouring", "lightning-rainy", "hail", "snowy-rainy"]);
const wetHour = (e) => e && (WET.has(e.condition) || +e.precipitation > .1 || +e.precipitation_probability >= 50);
const F_START = 1, F_PAUSE = 2, F_DOCK = 4, UNK = "—"; // an entity that exists, its state not known yet
const ariaDis = (e, d) => (d ? e.setAttribute("aria-disabled", "true") : e.removeAttribute("aria-disabled"));

// ---------- drawing helpers ----------
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function inPoly(x, y, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
const polyArea = (p) => Math.abs(p.reduce((s, [x, y], i) => { const [u, v] = p[(i + 1) % p.length]; return s + x * v - u * y; }, 0)) / 2;
const centroid = (p) => { let a = 0, cx = 0, cy = 0; p.forEach(([x, y], i) => { const [u, v] = p[(i + 1) % p.length], f = x * v - u * y; a += f; cx += (x + u) * f; cy += (y + v) * f; }); return Math.abs(a) < 1 ? [p.reduce((s, v) => s + v[0], 0) / p.length, p.reduce((s, v) => s + v[1], 0) / p.length] : [cx / (3 * a), cy / (3 * a)]; };
function edgeDist(x, y, p) {
  let m = Infinity;
  p.forEach(([ax, ay], i) => { const [bx, by] = p[(i + 1) % p.length], dx = bx - ax, dy = by - ay, l = dx * dx + dy * dy, k = l ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l)) : 0; m = Math.min(m, Math.hypot(x - ax - k * dx, y - ay - k * dy)); });
  return m;
}
function lensMap(band) {
  const s = 128, c = document.createElement("canvas"); c.width = c.height = s; const x = c.getContext("2d"); const d = x.createImageData(s, s); const b = band * s;
  for (let j = 0; j < s; j++) for (let i = 0; i < s; i++) {
    const dl = i / b, dr = (s - 1 - i) / b, dt = j / b, db = (s - 1 - j) / b; let r = .5, g = .5;
    if (dl < 1) r += .5 * (1 - dl) * (1 - dl); else if (dr < 1) r -= .5 * (1 - dr) * (1 - dr);
    if (dt < 1) g += .5 * (1 - dt) * (1 - dt); else if (db < 1) g -= .5 * (1 - db) * (1 - db);
    const k = (j * s + i) * 4; d.data[k] = r * 255; d.data[k + 1] = g * 255; d.data[k + 2] = 128; d.data[k + 3] = 255;
  }
  x.putImageData(d, 0, 0); return c.toDataURL();
}
// ---------- the garden model, built once from config.garden ----------
function buildModel(cfg) {
  const g = cfg.garden; if (!g || typeof g !== "object") return null;
  const P = (p) => (Array.isArray(p) ? p.filter((v) => Array.isArray(v) && Number.isFinite(+v[0]) && Number.isFinite(+v[1])).map((v) => [+v[0], +v[1]]) : []);
  const zones = (Array.isArray(g.zones) ? g.zones : []).map((z, i) => ({ id: z.id ?? i + 1, name: z.name || `Zone ${z.id ?? i + 1}`, poly: P(z.poly), area: Number.isFinite(+z.area_m2) && z.area_m2 !== null ? +z.area_m2 : null })).filter((z) => z.poly.length > 2);
  const boundary = P(g.boundary);
  const ng = (Array.isArray(g.nogo) ? g.nogo : []).map((n) => P(n && n.poly)), nogo = ng.filter((p) => p.length > 2), walls = ng.filter((p) => p.length === 2); // a no-go line has two points
  const spots = (Array.isArray(g.spots) ? g.spots : []).map((n) => P(n && n.poly)).filter((p) => p.length > 2), points = (Array.isArray(g.points) ? g.points : []).filter((q) => q && Number.isFinite(+q.x) && Number.isFinite(+q.y));
  // label point: on open lawn, away from the edges and any no-go zone, near the middle
  zones.forEach((z) => {
    if (z.area == null) z.area = polyArea(z.poly) / 1e6;
    const [cx, cy] = centroid(z.poly), xs = z.poly.map((v) => v[0]), ys = z.poly.map((v) => v[1]), x0 = Math.min(...xs), y0 = Math.min(...ys), sx = (Math.max(...xs) - x0) / 16, sy = (Math.max(...ys) - y0) / 16;
    const inner = nogo.filter((n) => n.some(([x, y]) => inPoly(x, y, z.poly)));
    let best = -Infinity; z.lx = cx; z.ly = cy;
    for (let i = 1; i < 16; i++) for (let j = 1; j < 16; j++) {
      const x = x0 + i * sx, y = y0 + j * sy; if (!inPoly(x, y, z.poly) || inner.some((n) => inPoly(x, y, n))) continue;
      const d = Math.min(edgeDist(x, y, z.poly), ...inner.map((n) => edgeDist(x, y, n))), score = Math.min(d, 1800) - .15 * Math.hypot(x - cx, y - cy);
      if (score > best) { best = score; z.lx = x; z.ly = y; }
    }
  });
  const paths = (Array.isArray(g.paths) ? g.paths : []).map((n) => P(n && n.poly)).filter((p) => p.length > 1);
  const dock = g.dock && Number.isFinite(+g.dock.x) && Number.isFinite(+g.dock.y) ? { x: +g.dock.x, y: +g.dock.y, a: +g.dock.a || 0 } : null;
  const all = [...boundary, ...zones.flatMap((z) => z.poly), ...nogo.flat(), ...paths.flat(), ...(dock ? [[dock.x, dock.y]] : [])];
  if (!zones.length && boundary.length < 3) return null;
  let minX = Math.min(...all.map((v) => v[0])), maxX = Math.max(...all.map((v) => v[0])), minY = Math.min(...all.map((v) => v[1])), maxY = Math.max(...all.map((v) => v[1]));
  const m = Math.max(400, (maxX - minX + maxY - minY) * .015); minX -= m; maxX += m; minY -= m; maxY += m; // hedge and dock fit inside
  const obstacles = Array.isArray(g.obstacles) ? g.obstacles.filter((o) => o && typeof o === "object") : [];
  return { zones, boundary, nogo, walls, spots, points, paths, dock, obstacles, map_id: g.map_id, minX, maxX, minY, maxY, W: maxX - minX, H: maxY - minY, area: zones.reduce((s, z) => s + z.area, 0) };
}

// the garden as a drone photo: photo textures at their real size, soft sun shadows, evening or day grading.
// A maps world mm to canvas device px [a,b,c,d,e,f]; the canvas covers the whole card, so the land runs on past the hedge.
function drawGarden(cv, M, A, day, dpr, mowerIn, tod = "day", f = 1) { // day: always true since 0.5.1 (the sunlit look); tod only tints
  const c = cv.getContext("2d"); c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, cv.width, cv.height);
  const K = Math.hypot(A[0], A[1]), CW = cv.width, CH = cv.height; // device px per mm
  const W = () => c.setTransform(...A), D = () => c.setTransform(1, 0, 0, 1, 0, 0);
  const path = (p, close = true) => { c.beginPath(); p.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); if (close) c.closePath(); };
  // a photo texture laid at its real size (m per tile), anchored to the garden so it does not swim when the card resizes
  const tex = (name, metres, fb) => {
    const im = IMG[name]; if (!im) return fb;
    const p = c.createPattern(im, "repeat"), s = metres * 1000 * K / im.width; p.setTransform(new DOMMatrix([s, 0, 0, s, A[4], A[5]])); return p;
  };
  const sun = [10 * dpr, 14 * dpr]; // shadows fall to the lower right on screen
  const outer = M.boundary.length > 2 ? M.boundary : null;
  const r = rng(77);
  // 1. the land around: clipped hedge everywhere, a few small trees in it, never over a lawn
  c.fillStyle = tex("hedge", 2.4, "#3f6e2e"); c.fillRect(0, 0, CW, CH);
  const band = 1300; // a gravel walk around the boundary, so the hedge never sits on the lawn
  if (outer && IMG.tree) {
    const xs = outer.map((v) => v[0]), ys = outer.map((v) => v[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const pts = [];
    for (let i = 0; i < 160; i++) { const x = x0 - 8000 + r() * (x1 - x0 + 16000), y = y0 - 8000 + r() * (y1 - y0 + 16000), d = 1600 + r() * 1600;
      if (inPoly(x, y, outer) || edgeDist(x, y, outer) < band + d / 2 + 600 || M.zones.some((z) => inPoly(x, y, z.poly) || edgeDist(x, y, z.poly) < band + d / 2 + 600)) continue;
      if (pts.some(([u, v, e]) => Math.hypot(u - x, v - y) < (e + d) * .55)) continue; pts.push([x, y, d]); }
    pts.sort((a, b) => b[1] - a[1]);
    for (const [x, y, d] of pts) { const [sx, sy] = [A[0] * x + A[2] * y + A[4], A[1] * x + A[3] * y + A[5]], s = d * K; if (sx < -s || sy < -s || sx > CW + s || sy > CH + s) continue;
      c.save(); c.shadowColor = "rgba(0,0,0,.45)"; c.shadowBlur = 8 * dpr; c.shadowOffsetX = sun[0] * .8; c.shadowOffsetY = sun[1] * .8; c.drawImage(IMG.tree, sx - s / 2, sy - s / 2, s, s); c.restore(); }
  }
  if (outer) { // 2. gravel inside the boundary and in the walk around it
    c.save(); c.lineJoin = "round"; c.strokeStyle = c.fillStyle = tex("gravel", 1.6, "#c8bca6"); c.lineWidth = 2 * band * K;
    c.shadowColor = "rgba(0,0,0,.35)"; c.shadowBlur = 10 * dpr; W(); path(outer); D(); c.stroke(); c.shadowColor = "transparent"; c.fill(); c.restore();
  }
  // 3. paths: stepping stones in the mulch (a line), or a gravel area (a polygon with real width)
  M.paths.forEach((p) => {
    const wide = p.length > 2 && polyArea(p) / (p.reduce((s, v, i) => s + (i ? Math.hypot(v[0] - p[i - 1][0], v[1] - p[i - 1][1]) : 0), 0) || 1) > 150;
    c.save();
    if (wide) { W(); path(p); D(); c.fillStyle = tex("gravel", 1.6, "#b9ad98"); c.shadowColor = "rgba(0,0,0,.3)"; c.shadowBlur = 3 * dpr; c.fill(); }
    else {
      const rr = rng(3), seg = p.slice(1).map((v, i) => Math.hypot(v[0] - p[i][0], v[1] - p[i][1])), total = seg.reduce((a, b) => a + b, 0);
      for (let s = 300; s < total; s += 640) {
        let i = 0, d = s; while (i < seg.length - 1 && d > seg[i]) d -= seg[i++];
        const [x0, y0] = p[i], [x1, y1] = p[i + 1], k = d / (seg[i] || 1), ang = Math.atan2(y1 - y0, x1 - x0);
        W(); c.translate(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k); c.rotate(ang + (rr() - .5) * .3);
        c.beginPath(); c.roundRect(-220, -300, 440, 600, 70); D();
        c.fillStyle = tex("stone", 1.4, day ? "#d9d2c4" : "#8b867b"); c.shadowColor = "rgba(0,0,0,.55)"; c.shadowBlur = 3 * dpr; c.shadowOffsetX = 1.5 * dpr; c.shadowOffsetY = 2 * dpr; c.fill(); c.shadowColor = "transparent";
        c.strokeStyle = "rgba(255,255,255,.22)"; c.lineWidth = .8 * dpr; c.stroke();
      }
    }
    c.restore();
  });
  // 4. lawns: cut grass laid into the soil (a thin earth edge), faint mowing lines along the longest edge
  M.zones.forEach((z) => {
    W(); path(z.poly); D(); c.lineJoin = "round"; c.strokeStyle = day ? "#5a4630" : "#2a2016"; c.lineWidth = Math.max(3 * dpr, 140 * K); c.stroke();
    c.save(); W(); path(z.poly); D(); c.fillStyle = tex("grass", 3.2, day ? "#5f9a3c" : "#2f5a2a"); c.fill(); c.fillStyle = "rgba(190,200,90,.13)"; c.fill(); c.restore();
    c.save(); W(); path(z.poly); c.clip();
    let best = 0, ang = 0; z.poly.forEach(([x, y], i) => { const [u, v] = z.poly[(i + 1) % z.poly.length], l = Math.hypot(u - x, v - y); if (l > best) { best = l; ang = Math.atan2(v - y, u - x); } });
    const R = Math.max(...z.poly.map(([x, y]) => Math.hypot(x - z.lx, y - z.ly))) + 900;
    c.translate(z.lx, z.ly); c.rotate(ang);
    for (let k = -Math.ceil(R / 1100); k <= Math.ceil(R / 1100); k++) { // mowing stripes: the blades lean one way then the other, a lane wide
      c.fillStyle = k % 2 ? "rgba(255,255,225,.09)" : "rgba(0,20,0,.11)"; c.fillRect(-R, k * 1100, 2 * R, 1100);
    }
    c.rotate(-ang);
    const zr = rng(z.id * 13 + 5);
    for (let i = 0; i < 14; i++) { // patches of lusher and drier grass
      const x = (zr() - .5) * 2 * R * .8, y = (zr() - .5) * 2 * R * .8, rad = 1200 + zr() * 2600, g = c.createRadialGradient(x, y, 0, x, y, rad), col = i % 3 ? "20,40,0" : "210,220,120";
      g.addColorStop(0, `rgba(${col},${i % 3 ? .09 : .07})`); g.addColorStop(1, `rgba(${col},0)`); c.fillStyle = g; c.fillRect(x - rad, y - rad, 2 * rad, 2 * rad);
    }
    c.setTransform(1, 0, 0, 1, 0, 0);
    W(); path(z.poly); D(); for (const [w, a] of [[14, .08], [7, .1], [3, .14]]) { c.strokeStyle = `rgba(10,30,5,${a})`; c.lineWidth = w * dpr; c.stroke(); } // the edge sits a little lower than the lawn
    c.restore();
  });
  // 5. no-go: a flower bed on mulch, a thin red dashed line says the mower keeps out
  M.nogo.forEach((p) => {
    W(); path(p); D(); c.fillStyle = tex("mulch", 2.2, "#3a281c"); c.fill();
    c.save(); W(); path(p); D(); c.clip();
    W(); path(p); D(); c.fillStyle = tex("flowers", 3, "#7d4f9a"); c.fill();
    W(); path(p); D(); c.strokeStyle = "rgba(40,25,10,.55)"; c.lineWidth = Math.max(6 * dpr, 300 * K); c.stroke(); // mulch rim
    c.restore();
    W(); path(p); D(); c.setLineDash([6 * dpr, 5 * dpr]); c.strokeStyle = day ? "rgba(215,0,21,.8)" : "rgba(255,105,97,.85)"; c.lineWidth = 1.6 * dpr; c.stroke(); c.setLineDash([]);
  });
  // 7. the station: a plain dark plate with a lighter hood strip at its back, at least as large as the mower sprite
  if (M.dock) {
    const d = M.dock, u = [Math.cos(d.a * Math.PI / 180), Math.sin(d.a * Math.PI / 180)], L = 900 * f, k = 140 + .1 * L;
    const ctr = [d.x - k * u[0], d.y - k * u[1]], tw = [ctr[0] - 1000 * u[0], ctr[1] - 1000 * u[1]], S = (q) => [A[0] * q[0] + A[2] * q[1] + A[4], A[1] * q[0] + A[3] * q[1] + A[5]];
    const [sx, sy] = S(ctr), [tx, ty] = S(tw), ang = Math.atan2(ty - sy, tx - sx) + Math.PI / 2, hL = L * K, hW = hL * .62;
    c.save(); c.translate(sx, sy); c.rotate(ang);
    c.shadowColor = "rgba(0,0,0,.55)"; c.shadowBlur = 8 * dpr; c.shadowOffsetX = sun[0] * .6; c.shadowOffsetY = sun[1] * .6;
    c.fillStyle = "#2b2e33"; c.beginPath(); c.roundRect(-hW / 2, -hL / 2, hW, hL, hW * .14); c.fill();
    c.shadowColor = "transparent"; c.fillStyle = "#4a4f57"; c.beginPath(); c.roundRect(-hW * .42, -hL * .47, hW * .84, hL * .22, hW * .1); c.fill();
    const lc = mowerIn ? "#5CF08A" : "#7CC4FF"; c.beginPath(); c.arc(0, -hL * .3, Math.max(1.5 * dpr, hL * .018), 0, 7); c.fillStyle = lc; c.shadowColor = lc; c.shadowBlur = 10 * dpr; c.fill();
    c.restore();
  }
  // 8. light: always the sunlit garden; low sun warms it a little, night only tints it (about 12 % darker), so the lawn always reads
  c.save();
  { const g = c.createLinearGradient(0, 0, CW, CH); g.addColorStop(0, "rgba(255,244,214,.16)"); g.addColorStop(1, "rgba(30,50,20,.12)"); c.fillStyle = g; c.fillRect(0, 0, CW, CH); }
  if (tod === "dawn" || tod === "golden") { const g = c.createLinearGradient(tod === "dawn" ? CW : 0, 0, tod === "dawn" ? 0 : CW, CH); g.addColorStop(0, "rgba(255,180,90,.22)"); g.addColorStop(1, "rgba(255,180,90,0)");
    c.globalCompositeOperation = "soft-light"; c.fillStyle = g; c.fillRect(0, 0, CW, CH); c.globalCompositeOperation = "source-over"; }
  else if (tod === "night" || tod === "dusk") { c.globalCompositeOperation = "multiply"; c.fillStyle = tod === "night" ? "#dde2ee" : "#ece8ec"; c.fillRect(0, 0, CW, CH); c.globalCompositeOperation = "source-over"; }
  const v = c.createRadialGradient(CW / 2, CH / 2, Math.min(CW, CH) * .35, CW / 2, CH / 2, Math.hypot(CW, CH) * .62); v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(20,35,15,.18)"); c.fillStyle = v; c.fillRect(0, 0, CW, CH);
  c.restore();
}


const HTML = `
<div class="screen" part="screen">
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs class="defs">
  <filter id="lensP" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feImage class="lm" data-band=".30" result="map" preserveAspectRatio="none" x="0" y="0" width="100%" height="100%"/><feDisplacementMap in="SourceGraphic" in2="map" scale="40" xChannelSelector="R" yChannelSelector="G"/></filter>
  <filter id="lensR" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feImage class="lm" data-band=".42" result="map" preserveAspectRatio="none" x="0" y="0" width="100%" height="100%"/><feDisplacementMap in="SourceGraphic" in2="map" scale="44" xChannelSelector="R" yChannelSelector="G"/></filter>
</defs></svg>
<div class="bg" aria-hidden="true"><i class="hedge"></i><i class="floor"></i><i class="shade"></i></div>
<div class="first">
  <header class="lg panel state" aria-live="polite"><div class="eyebrow"></div><h1><span class="ttl">…</span></h1><p class="sub"></p><p class="sub2"></p></header>
  <section class="lcol" role="group"></section>
  <div class="stage" role="group"><svg class="ring" aria-hidden="true"></svg><div class="hwrap"><svg class="hground" aria-hidden="true"></svg><img class="hm" alt="" aria-hidden="true"><button class="hpin" data-act="pins" aria-pressed="false"></button>
    <div class="hls"></div>
  </div><div class="big" role="status"><b></b><span></span></div><div class="ustage"></div><div class="halerts" role="status"></div></div>
  <div class="hchips" role="group"></div>
  <div class="garden">
    <div class="map">
      <div class="glow"></div><canvas class="lawn" aria-hidden="true"></canvas><canvas class="cut" aria-hidden="true"></canvas><canvas class="trl" aria-hidden="true"></canvas>
      <svg class="ov" xmlns="http://www.w3.org/2000/svg" role="img"><defs>
        <radialGradient id="mgGlow"><stop offset="0" stop-color="#9dffb8" stop-opacity=".5"/><stop offset="1" stop-color="#9dffb8" stop-opacity="0"/></radialGradient>
        <radialGradient id="mgSweep" cx="0" cy="0" r="1" gradientUnits="objectBoundingBox"><stop offset="0" stop-color="#d9fff0" stop-opacity=".55"/><stop offset="1" stop-color="#d9fff0" stop-opacity="0"/></radialGradient>
        <linearGradient id="mgBeam" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#fff4d6" stop-opacity=".55"/><stop offset="1" stop-color="#fff4d6" stop-opacity="0"/></linearGradient>
        <clipPath id="mgWclip"><path/></clipPath><filter id="mgWblur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="8"/></filter>
        <radialGradient id="mgShadow"><stop offset=".55" stop-color="#000" stop-opacity=".5"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
      </defs><g class="wifi" clip-path="url(#mgWclip)"></g><g class="trail"></g><g class="sels"></g><g class="obs"></g><g class="fx"></g><g class="mower"></g><g class="mpct"></g><g class="ghost"></g></svg>
      <div class="lbls"></div>
    </div>
    <div class="gtop"><div class="alerts" role="status"></div><div class="chips"></div></div>
    <div class="mfoot">
      <div class="lg scrub"><button class="lg round play" data-act="play"></button><input class="rng" type="range" min="0" max="1000" step="1" value="1000"><span class="st"></span></div>
      <div class="lg mhint"></div>
      <div class="lg callout"><div class="ct"><b></b><small></small></div><button class="lg tint go" data-act="mowzones" data-pk="start">${svg("play", 20, "width:15px;height:15px")}<span></span></button><button class="x" data-act="zinfo">${svg("info")}</button><button class="x" data-act="unsel">${svg("close")}</button></div>
      <div class="lg wleg" aria-hidden="true"><span class="wl"></span><i></i><span class="ws"></span></div>
      <div class="zb"><button class="lg round m3btn" data-act="m3d" aria-haspopup="dialog">${svg("cube")}</button><button class="lg round wbtn" data-act="wmap" aria-pressed="false">${svg("wifi")}</button><button class="lg round" data-act="zout">${svg("minus")}</button><button class="lg round" data-act="zin">${svg("plus")}</button><button class="lg round" data-act="zfit">${svg("fit")}</button></div>
    </div>
    <div class="lg panel pop" role="dialog"></div>
    <div class="lg panel mebar" role="group" hidden></div>
    <div class="setup"></div>
    <div class="m3d" role="dialog" hidden><canvas tabindex="0"></canvas><div class="m3top"><b class="lg m3t"></b><button class="lg round" data-act="m3x">${svg("close")}</button></div><div class="lg m3msg" role="status"></div><div class="lg m3hint"></div></div>
  </div>
  <section class="lg panel main">
    <div class="phead"><b class="ptitle t"></b>
      <div class="seg ptabs" role="tablist" aria-label="Panels"><span class="lg well"></span><span class="lg lens"></span>
        <button class="t" role="tab" data-tab="mow"></button><button class="t" role="tab" data-tab="map"></button><button class="t" role="tab" data-tab="schedule"></button><button class="t" role="tab" data-tab="history"></button><button class="t" role="tab" data-tab="care"></button><button class="t" role="tab" data-tab="settings"></button>
      </div><div class="pills"></div>
    </div>
    <div class="pane mow"><div class="sec live"><b class="t"></b><em class="t"></em></div><div class="slot"></div><div class="mrest"><div class="sec zs"><b class="t"></b><em class="t"></em></div><div class="zhost"><section class="quick" role="group"></section></div><div class="opts" role="group"></div></div></div>
    <div class="pane map"><div class="mslot"></div><div class="layers" role="group"></div><div class="mlist"></div></div>
    <div class="pane schedule"><div class="today"><section class="ready" role="group"></section></div><div class="plist"></div></div>
    <div class="pane history"><section class="glance" role="group"></section><div class="hist"></div></div>
    <div class="pane care"></div>
    <div class="pane settings"></div>
  </section>
  <section class="lg panel dock">
    <div class="row">
      <button class="lg tint start" data-act="primary" data-pk="start"><span class="orb"></span><span class="tx"><b></b><small></small></span></button>
      <button class="lg round rbtn" data-act="stop" data-pk="stop"><i class="stopi"></i></button>
      <button class="lg round rbtn" data-act="dock" data-pk="dock">${svg("home")}</button>
      <button class="lg round rbtn setb" data-ptab="settings">${svg("gear", 24)}</button>
    </div>
    <div class="cmdnote t">${svg("lock")}<span></span></div>
    <div class="wx"></div>
    <i class="vsep"></i>
    <div class="hgt"><div class="hh"><span></span><b></b></div><input class="hr" type="range"><div class="ht"><span></span><span></span></div></div>
    <div class="dmode"></div>
  </section>
  <nav class="lg tabbar"><span class="lg lens tablens"></span>
    <button class="tab" data-ptab="mow">${svg("leaf", 24)}<span></span></button>
    <button class="tab" data-ptab="map">${svg("map", 20)}<span></span></button>
    <button class="tab" data-ptab="schedule">${svg("cal", 24)}<span></span></button>
    <button class="tab" data-ptab="history">${svg("clock", 20)}<span></span></button>
    <button class="tab" data-ptab="care">${svg("heart", 24)}<span></span></button>
  </nav>
  <div class="rbubh"></div>
  <div class="scrim"><div class="dlg lg panel" role="alertdialog" aria-modal="true"></div></div>
</div>
</div>`;

class MowerGlassCard extends HTMLElement {
  static getStubConfig() { return { entity_prefix: "dreame_a1_pro", theme: "auto" }; }
  getCardSize() { return 12; }
  getGridOptions() { return { columns: "full", rows: 12 }; }

  setConfig(config) {
    if (!config || typeof config !== "object") throw new Error("mower-glass-card: config missing");
    this._cfg = config;
    const ci = this._ci = {}; // the owner's own photos: hidden until loaded (no flash of the bundled one), the bundled one if a photo fails
    this._photoQ = PHOTO_CFG.filter(([k]) => config[k]);
    for (const [, n] of this._photoQ) ci[n] = null;
    this._loadPhotos();
    this._resolve(this._hass && this._hass.states);
    this._M = null; this._mi = undefined; this._ed = this._me = null; this._garden();
    this._sel = []; this._mapKey = null; this._trail = []; this._pop = null; this._scrub = null; this._live = null; this._vz = 1; this._vx = 0; this._vy = 0;
    if (this._root) this._liveLoop();
    if (this._root) this._full();
  }
  // entity ids: the config's override by key, else the first candidate that exists, else the 0.1 name
  _resolve(H) {
    const c = this._cfg || {}, p = c.entity_prefix || "dreame_a1_pro", ov = c.entities || {}, e = { mower: ov.mower || `lawn_mower.${p}` };
    for (const [k, [d, ...sf]] of Object.entries(ENT)) e[k] = ov[k] || sf.map((x) => `${d}.${p}_${x}`).find((id) => H && H[id]) || `${d}.${p}_${sf[sf.length - 1]}`;
    e.weather = c.weather || (H && Object.keys(H).find((k) => k.startsWith("weather."))) || "weather.none";
    e.sun = "sun.sun";
    this._e = e;
  }
  // a photo given as media-source://media_source/local/... stays behind HA's login (/local is public): it is resolved
  // to a signed URL once hass is known; the loaded Image is kept, so the short-lived signature does not matter
  _loadPhotos() {
    const ci = this._ci, cfg = this._cfg, h = this._hass;
    this._photoQ = (this._photoQ || []).filter(([k, n]) => {
      const u = String(cfg[k]), media = u.startsWith("media-source://");
      if (media && !h) return true;
      const fail = () => { delete ci[n]; if (this._ci === ci && this._root) this._full(); };
      const i = new Image();
      i.onload = () => { ci[n] = i; if (this._ci === ci && this._root) { this._heroKey = this._sprKey = null; this._full(); } };
      i.onerror = fail;
      if (!media) i.src = u;
      else h.callWS({ type: "media_source/resolve_media", media_content_id: u }).then((r) => { i.src = r.url; }, fail);
      return false;
    });
  }
  set hass(h) {
    this._hass = h;
    if (!this._cfg) return;
    if (this._photoQ && this._photoQ.length) this._loadPhotos();
    this._resolve(h && h.states); this._garden();
    if (!this._root) return;
    const used = this._ids().map((k) => h && h.states && h.states[k]), dark = !!(h && h.themes && h.themes.darkMode);
    if (this._used && used.every((s, i) => s === this._used[i]) && dark === this._dark) return; // nothing this card shows changed
    this._used = used; this._dark = dark;
    this._update();
  }
  get hass() { return this._hass; }
  _garden() { // the config's garden, with the mower's own items as the add-on's Map items sensor has them now
    const g = this._cfg.garden, s = this.st("map_items"), a = s && s.attributes && Array.isArray(s.attributes.zones) ? s.attributes : null, key = a ? JSON.stringify(a) : "";
    if (this._mi === key) return; this._mi = key;
    const live = a && g && typeof g === "object" && (g.map_id == null || a.map_id == null || g.map_id === a.map_id), nm = new Map(live ? a.zones.map((z) => [z.id, z.name]) : []);
    this._G = live ? { ...g, zones: (Array.isArray(g.zones) ? g.zones : []).map((z) => (nm.get(z.id) ? { ...z, name: nm.get(z.id) } : z)), nogo: a.nogo || [], spots: a.spots || [], points: a.points || [], edges: a.edges && a.edges.length ? a.edges : g.edges } : g;
    this._M = buildModel({ ...this._cfg, garden: this._G }); this._mapKey = null;
  }
  _btn(n) { return `button.${this._cfg.entity_prefix || "dreame_a1_pro"}_${n}`; }
  _ids() { return [...Object.values(this._e), ...[...SET, ...XSET, ...MORE].map(([k]) => this._setEnt(k)).filter(Boolean), ...ACTS.map(([, n]) => this._btn(n)), "sun.sun"]; }
  _writable(e) { const s = e && this._hass && this._hass.states[e]; return !!s && ["switch", "select", "number", "text"].includes(e.split(".")[0]) && !BAD.has(s.state) && !!(this.feat & (F_START | F_PAUSE | F_DOCK)); }
  connectedCallback() {
    if (!this._root) this._build();
    this._ro = new ResizeObserver(() => { cancelAnimationFrame(this._raf); this._raf = requestAnimationFrame(() => this._full()); });
    this._ro.observe(this);
    this._onWin = () => this._full(); window.addEventListener("resize", this._onWin);
    if (this._cfg) { this._full(); this._liveLoop(); }
    IMG_READY.then(() => { if (this._cfg) this._full(); }); // a texture that arrived late
  }
  disconnectedCallback() { if (this._m3) this._m3.stop(); if (this._ro) this._ro.disconnect(); (this._rechk || []).forEach(clearTimeout); window.removeEventListener("resize", this._onWin); clearTimeout(this._pendT); clearTimeout(this._liveT); clearTimeout(this._setT); this._stopPlay(); this._fcStop(); }

  // ---------- helpers ----------
  $(s) { return this._root.querySelector(s); }
  $$(s) { return [...this._root.querySelectorAll(s)]; }
  get lang() { const l = String(this._cfg.language || (this._hass && this._hass.language) || "en").slice(0, 2); return T[l] ? l : "en"; }
  get t() { return T[this.lang]; }
  st(k) { const s = this._hass && this._hass.states && this._hass.states[this._e[k] || k]; return s || null; }
  sv(k) { const s = this.st(k); return s ? s.state : undefined; }
  ok(k) { return !BAD.has(this.sv(k)); }
  num(k) { const v = parseFloat(this.sv(k)); return Number.isFinite(v) ? v : null; }
  attr(k, a) { const s = this.st(k); return s && s.attributes ? s.attributes[a] : undefined; }
  n(v, d = 0) { return Number(v).toLocaleString(this.lang, { maximumFractionDigits: d, minimumFractionDigits: 0 }); }
  get online() { const m = this.sv("mower"); if (m === undefined || m === "unavailable") return false; return this.sv("online") !== "off"; }
  get feat() { return +this.attr("mower", "supported_features") || 0; }
  _setEnt(k) { // a setting's entity: the config's, else the first domain that exists (switch, select or number are writable)
    const [, ...sf] = [...SET, ...XSET, ...MORE].find((x) => x[0] === k), o = this._cfg.entities && this._cfg.entities[sf[0]]; if (o) return o;
    const p = this._cfg.entity_prefix || "dreame_a1_pro", H = this._hass && this._hass.states;
    for (const d of ["switch", "select", "number", "text"]) for (const x of sf) for (const n of [x, "set_" + x]) { const e = `${d}.${p}_${n}`; if (H && H[e]) return e; } // 0.3 writes through "Set ..." entities
    for (const d of ["binary_sensor", "sensor"]) for (const x of sf) { const e = `${d}.${p}_${x}`; if (H && H[e]) return e; }
    return null;
  }
  call(pk, domain, service, data, target) {
    if (!this._hass || !this.online || (pk && this._pend[pk])) return false; // a second tap while sending is ignored
    if (pk) { this._pend[pk] = { t: Date.now() + 5000, used: this._used }; this._schedulePend(); }
    try { const r = this._hass.callService(domain, service, data, target); if (r && r.catch) r.catch((e) => console.warn("mower-glass-card:", e && e.message)); } catch (e) { console.warn("mower-glass-card:", e); }
    this._update();
    return true;
  }
  _cmd(pk, payload) { return this.call(pk, "mqtt", "publish", { topic: "mower_local/command", payload: JSON.stringify(payload) }); }
  _schedulePend() {
    clearTimeout(this._pendT);
    const keys = Object.keys(this._pend); if (!keys.length) return;
    const next = Math.min(...keys.map((k) => this._pend[k].t)) - Date.now();
    this._pendT = setTimeout(() => { const now = Date.now(); Object.keys(this._pend).forEach((k) => { if (this._pend[k].t <= now) delete this._pend[k]; }); this._update(); this._schedulePend(); }, Math.max(50, next));
  }

  _build() {
    this._root = this.attachShadow({ mode: "open" });
    this._root.innerHTML = `<style>${STYLE}</style>${HTML}`;
    this._pend = {}; this._tab = "mow"; this._ptab = "mow"; this._dlg = null;
    const scr = this.$(".screen");
    if (window.CSS && CSS.supports("backdrop-filter", "url(#a) blur(1px)") && !/Apple/.test(navigator.vendor || "")) {
      scr.classList.add("fx"); this.$$("feImage.lm").forEach((e) => e.setAttribute("href", lensMap(+e.dataset.band)));
    }
    scr.addEventListener("click", (ev) => this._click(ev));
    scr.addEventListener("change", (ev) => { const e = ev.target; if (e.matches("select.inp[data-e]")) { const v = e.value; e.blur(); if (v !== this.sv(e.dataset.e)) this.call("set:" + e.dataset.e, "select", "select_option", { option: v }, { entity_id: e.dataset.e }); } });
    scr.addEventListener("input", (ev) => { if (this._ed && ev.target.matches(".sched .inp")) this._ed.start = ev.target.value; });
    scr.addEventListener("focusout", (ev) => { const e = ev.target, w = e.closest && e.closest(".win[data-e]"); // a window goes out once, when both times are left
      if (w) { if (w.contains(ev.relatedTarget)) return; const v = [...w.querySelectorAll("input")].map((i) => i.value).join("-"); if (/^\d\d:\d\d-\d\d:\d\d$/.test(v) && v !== this.sv(w.dataset.e)) this.call("set:" + w.dataset.e, "text", "set_value", { value: v }, { entity_id: w.dataset.e }); }
      else if (e.matches && e.matches(".inp.nm")) { const v = e.value.trim(), id = +e.dataset.z; if (v && v !== this._zname(id)) this._cmd("map", { action: "rename_zone", zone: id, name: v }); }
      if (e.matches && e.matches(".inp")) setTimeout(() => this._update(), 0); });
    scr.addEventListener("keydown", (ev) => { const rb = (ev.key === "Enter" || ev.key === " ") && ev.target.closest('div[role="button"]'); if (rb) { ev.preventDefault(); rb.click(); return; } if (ev.key === "Escape" && this._m3on) { this._m3Close(); return; } if (ev.key === "Escape" && (this._dlg || this._pop || this._hpop || this._rk || this._qn)) { if (this._dlg) this._dlg = null; else if (this._pop) this._pop = null; else if (this._hpop) this._hpop = null; else this._rk = this._qn = null; this._update(); } });
    this._zpWire(); this.$$(".pane").forEach((p) => p.addEventListener("scroll", () => this._fade(p), { passive: true }));
    this.$$(".ptabs button").forEach((b) => b.addEventListener("click", () => this._setTab(b.dataset.tab)));
    this.$$(".tabbar .tab,.setb").forEach((b) => b.addEventListener("click", () => this._setPtab(b.dataset.ptab)));
    this.$(".ov").addEventListener("click", (ev) => this._mapTap(ev));
    const hr = this.$(".hr");
    hr.addEventListener("input", () => { this._hDrag = true; const e = this._setEnt("height"), A = (e && this._hass.states[e] || {}).attributes || {}; this.$(".hh b").textContent = this._hfmt(+hr.value, A.unit_of_measurement); });
    hr.addEventListener("change", () => { this._hDrag = false; const e = this._setEnt("height"); if (this._writable(e) && +hr.value !== +this._hass.states[e].state) this.call("set:" + e, "number", "set_value", { value: +hr.value }, { entity_id: e }); else this._update(); });
    this._gestures();
  }

  // ---------- layout ----------
  // A foldable being opened or closed: iOS can report the old window (or side inset) for a moment, and send no event when it settles.
  _recheck() {
    const now = () => { const s = this._sap && getComputedStyle(this._sap); return [window.innerWidth, window.innerHeight, s && s.paddingLeft, s && s.paddingRight].join(); }, was = now();
    (this._rechk || []).forEach(clearTimeout);
    this._rechk = [250, 800, 2000, 4000].map((ms) => setTimeout(() => { if (this.isConnected && now() !== was) this._full(); }, ms));
  }
  _full() {
    if (!this._root || !this._cfg) return;
    const scr = this.$(".screen");
    if (this._cfg.height) scr.style.height = this._cfg.height;
    else if (this.getBoundingClientRect().height < 300) scr.style.height = `calc(${window.CSS && CSS.supports("height", "100dvh") ? "100dvh" : "100vh"} - var(--header-height, 56px) - env(safe-area-inset-top, 0px) - env(safe-area-inset-bottom, 0px))`;
    else { const r = this.getBoundingClientRect(), vis = Math.floor(window.innerHeight - r.top); scr.style.height = r.bottom > window.innerHeight + 1 && vis >= 300 ? vis + "px" : ""; }
    // iPhone Duo held sideways: iOS keeps a clock column on one side. When the page around the card does not keep it free (kiosk
    // dashboards zero HA's own inset), the card does: the garden still fills it, the content layer (.first) stops before it.
    if (!this._sap || !this._sap.isConnected) { this._sap = document.createElement("i"); this._sap.style.cssText = "position:absolute;width:0;height:0;visibility:hidden;pointer-events:none;padding:0 var(--ihg-sa-r,env(safe-area-inset-right,0px)) 0 var(--ihg-sa-l,env(safe-area-inset-left,0px))"; scr.appendChild(this._sap); }
    const sc = getComputedStyle(this._sap), br = this.getBoundingClientRect(); this._recheck();
    this._sar = Math.max(0, Math.round(parseFloat(sc.paddingRight) - Math.max(0, (window.innerWidth - br.right)))); this._sal = Math.max(0, Math.round(parseFloat(sc.paddingLeft) - Math.max(0, br.left)));
    scr.style.setProperty("--sar", this._sar + "px"); scr.style.setProperty("--sal", this._sal + "px");
    const cover = (this._sar >= 40 && scr.clientWidth < 600 || scr.clientWidth >= 600 && scr.clientWidth < 760 && scr.clientHeight >= 860 && scr.clientHeight <= 1080) && scr.clientHeight > scr.clientWidth; scr.classList.toggle("cover", cover); this._cover = cover; // also the open Duo held upright (≈669×951): the same big-mower layout
    if (cover) this._sar = 0; // .first runs under the side column there, the CSS keeps the corner free
    const W = this.$(".first").clientWidth, H = scr.clientHeight; if (!W || !H) return;
    const phone = cover || Math.min(W, H) < 600 && W < 1000;   // < 1000 : une fenêtre de bureau basse garde le desktop // by the short side: a phone either way up is a phone, a foldable's open screen (both sides >= 600) a tablet
    scr.classList.toggle("phone", phone); scr.classList.toggle("fold", !phone && W < 760); scr.classList.toggle("narrow", W < 400); scr.classList.toggle("short", phone && W > H); // a phone on its side: the dock goes on one row, the mower shrinks
    this._duo = !phone && W >= 760 && W < 1000 && H >= 560 && H < 760 && W / H >= 1.05; scr.classList.toggle("duo", this._duo); // a foldable's open screen held sideways: the mower large, its status in thin pills under it
    this._W = W; this._H = H; this._phone = phone;
    this._applyTabs(); this._update(true); this._layout(); this._update(true);
  }
  _layout() {
    // 0.5: a dusk garden stage; the state, its three cards and the mower on the left, the panel with six tabs on the right, the controls in one bar across the bottom; a phone stacks them
    const W = this._W, H = this._H, phone = this._phone, m = phone ? 12 : 20;
    const scr0 = this.$(".screen"), gd = this.$(".garden"), main = this.$(".main"), dock = this.$(".dock"), st = this.$(".state"), stg = this.$(".stage"), hc = this.$(".hchips"), lc = this.$(".lcol"), qk = this.$(".quick"), first = this.$(".first");
    const P = (e, o) => { for (const [k, v] of Object.entries(o)) e.style[k] = typeof v === "number" ? Math.round(v) + "px" : v; };
    for (const e of [gd, main, dock, st, stg, hc, lc, qk]) e.removeAttribute("style");
    hc.classList.remove("left"); // set again below in portrait only: a screen turned or unfolded to landscape centres the chips again
    const bot = (e) => e.offsetTop + e.offsetHeight;
    lc.classList.toggle("row", phone || W / H < 1.05);
    if (!phone) {
      this.$(".zhost").appendChild(qk);
      P(dock, { left: m - this._sal, right: m - this._sar, bottom: m }); let dockTop = H - m - dock.offsetHeight; // 0.5.3.2: under the iOS side column to the screen edge
      if (this._duo) {
      const x1 = m + Math.round((W + this._sar) * .425), row = (e, b) => { P(e, { left: m, width: x1 - m }); const t = b - e.offsetHeight; e.style.top = Math.round(t) + "px"; return e.offsetHeight ? t - 5 : b; };
      P(st, { left: m + 4, top: m, width: x1 - m - 4 });
      const y = row(lc, row(hc, dockTop - 10)); // tight gaps: a bigger mower (0.5.3.16)
      P(stg, { left: m, top: bot(st) + 2, width: x1 - m, height: Math.max(160, y - bot(st) - 2) });
      P(main, { left: x1 + 16, right: m - this._sar, top: m, width: "auto", bottom: H - dockTop + 14 });
    } else if (W / H >= 1.05) {
        const big = W >= 1300, lw = big ? 250 : 220, pw = big ? Math.min(540, Math.round(W * .37)) : 420, x1 = W - m - pw - 16; // x1: the right edge of the left and centre columns
        P(st, { left: m + 4, top: m + 4, width: x1 - m - 4 });
        P(lc, { left: m, top: bot(st) + 18, width: lw });
        const cl = m + lw + 16;
        if (bot(lc) > dockTop - 14 && bot(lc) <= H - m) { const h0 = dock.offsetHeight; dock.style.left = cl + "px"; if (dock.offsetHeight > h0 + 30) dock.style.left = (m - this._sal) + "px"; else dockTop = H - m - dock.offsetHeight; } // a low screen (a foldable on its side): the cards run down to the bottom, the bar beside them, unless the bar gains a row
        P(main, { left: "auto", right: m - this._sar, top: m, width: pw + this._sar, bottom: H - dockTop + 16 }); // 0.5.3.2: on under the side column, header row padded (CSS)
        P(hc, { left: cl, width: x1 - cl }); const hcTop = dockTop - 14 - hc.offsetHeight; hc.style.top = Math.round(hcTop) + "px";
        P(stg, { left: cl, top: bot(st) + 4, width: x1 - cl, height: Math.max(160, (hc.offsetHeight ? hcTop - 8 : dockTop - 14) - bot(st) - 4) });
      } else { // portrait tablet: state and chips beside the mower on top, the cards in a row, the panel below
        const half = Math.round((W - 2 * m) * .5); let sh = Math.min(360, H * .3);
        P(st, { left: m + 4, top: m + 4, width: half - 8 });
        P(hc, { left: m, width: half - 8, top: bot(st) + 14 }); hc.classList.add("left");
        if (W < 760) sh = Math.min(sh, Math.max(220, bot(hc) - m)); // a narrow portrait (a foldable open): the mower no taller than the title and chips beside it, the height goes to the panel
        P(stg, { left: m + half, top: m, width: W - 2 * m - half, height: sh });
        const mt = this._tab === "map"; lc.style.display = mt ? "none" : ""; // the Map tab takes the cards' row: a map needs the height more
        P(lc, { left: m, right: m, top: Math.max(m + sh, bot(hc)) + 12 });
        P(main, { left: m, right: m, top: mt ? Math.max(m + sh, bot(hc)) + 12 : bot(lc) + 14, bottom: H - dockTop + 16 });
      }
      main.classList.toggle("slim", main.offsetWidth < 480); main.classList.toggle("port", W / H < 1.05);
      main.style.setProperty("--slot", Math.round(Math.max(140, Math.min(230, (main.offsetHeight - 90) * .3))) + "px");
    if (this._duo) { const o = this.$(".opts").offsetHeight, h = this.$(".pane.mow").clientHeight, used = scr0.classList.contains("solo") || !this._M ? this.$(".sec.live").offsetHeight + (o ? o + 20 : 0) : this.$(".sec.live").offsetHeight + this.$(".sec.zs").offsetHeight + this.$(".quick").offsetHeight + 56;
      if (h) main.style.setProperty("--slot", Math.round(Math.max(140, Math.min(h, h - used))) + "px"); } // the map takes what the zones (one zone: the settings) leave
    } else {
      const scr = this.$(".screen"), pt = [...scr.classList].filter((c) => c.startsWith("pt-")); scr.classList.remove(...pt); scr.classList.add("pt-mow"); // measured as the Mow screen, whichever tab is open
      const sb = bot(st) + 8, dockTop = dock.offsetTop, lcH = lc.offsetHeight;
      const clk = this._cover ? 166 : 0, big = this._cover && W >= 600; P(hc, { top: Math.max(sb, clk), right: clk ? 6 : m }); // clk: under the Duo's clock, centred on it
      first.appendChild(qk); P(qk, { left: m, right: m }); const qH = qk.offsetHeight; // the zones fit on the Mow screen, or go to the Schedule tab
      const room = dockTop - 8 - sb - lcH - 8, fits = !big && qH > 0 && room - qH - 8 >= (clk ? 330 : 140); // big: the open Duo upright, the mower takes the room (zones in Schedule) // folded Duo: the mower keeps the height, the zones are in the Schedule tab
      if (!fits) this.$(".today").appendChild(qk), qk.removeAttribute("style");
      if (scr.classList.contains("short") && room < Math.max(100, hc.offsetHeight)) { // a wide phone on its side: no room under the mower, the cards go beside it
        const sh = Math.max(hc.offsetHeight, lcH, Math.min(230, dockTop - 8 - sb)), sw = Math.round((W - 2 * m - hc.offsetWidth - 16) * .4);
        P(stg, { left: m, top: sb, width: sw, height: sh }); P(lc, { left: m + sw + 8, right: m + hc.offsetWidth + 8 }); lc.style.top = Math.round(sb + (sh - lc.offsetHeight) / 2) + "px";
      } else {
      const sh = Math.max(scr.classList.contains("short") ? 0 : 140, Math.min(clk ? (big ? 2000 : 400) : 230, fits ? room - qH - 8 : room), clk ? 0 : hc.offsetHeight);
      P(stg, { left: m, top: sb, width: clk ? W - 92 - m : W - 2 * m - hc.offsetWidth - 8, height: sh });
      P(lc, { left: m, right: clk && bot(hc) > sb + sh ? 92 : m, top: sb + sh + 8 });
      if (clk) scr.style.setProperty("--hz", Math.round(sb + sh * .72) + "px"); // the lawn starts behind the wheels
      if (fits) qk.style.top = Math.round(bot(lc) + 8) + "px";
      }
      P(gd, { left: 8, top: sb, width: W - 16, height: Math.max(120, H - 92 - sb) });
      if (clk) P(gd, { left: 0, top: 0, width: W, height: H }); // folded Duo: the garden runs to every edge, under the title and the tabs
      scr.classList.remove("pt-mow"); scr.classList.add(...pt);
    }
    this._bg();
    this._slot(); this._seat(); this._mapKey = null; this._heroKey = null;
  }
  _bg() { // the stage behind the card: a hedge wall over a striped lawn, from the map's own textures
    const hd = this.$(".bg .hedge"), fl = this.$(".bg .floor");
    if (IMG.hedge && !hd.style.backgroundImage) hd.style.backgroundImage = `url("${IMG.hedge.src}")`;
    if (IMG.grass && !fl.style.backgroundImage) fl.style.backgroundImage = `repeating-linear-gradient(90deg,rgba(255,255,255,.07) 0 90px,rgba(0,0,0,.1) 90px 180px),url("${IMG.grass.src}")`;
  }
  // the one garden: over the Mow pane's live slot (a still view of the zone being mown, a tap opens the Map tab) or filling the Map pane
  _slot() {
    const gd = this.$(".garden"), live = !this._phone && this._tab === "mow", was = gd.classList.contains("live");
    if (live !== was) {
      if (live && this._box && this._vz > 1.001) { const B = this._box; this._mv = { z: this._vz, c: this._PW((B.gw / 2 - B.mL - this._vx) / this._vz, (B.gh / 2 - B.mT - this._vy) / this._vz) }; } // the Map view comes back after a visit to Mow
      else if (live) this._mv = null;
      if (!live) { this._vz = 1; this._vx = this._vy = 0; this._fzK = null; }
      gd.classList.toggle("live", live); this._mapKey = null;
    }
    if (this._phone) return;
    const s = this.$(live ? ".pane.mow .slot" : ".pane.map .mslot"); if (!s || !s.offsetWidth) return;
    const f = this.$(".first").getBoundingClientRect(), r = s.getBoundingClientRect();
    Object.assign(gd.style, { left: Math.round(r.left - f.left) + "px", top: Math.round(r.top - f.top) + "px", width: Math.round(r.width) + "px", height: Math.round(r.height) + "px" });
  }
  _seat() {
    const s = this.$(".ptabs"), on = s.querySelector("button.on"), l = s.querySelector(".lens");
    if (on && on.offsetWidth) { l.style.display = ""; l.style.left = on.offsetLeft + "px"; l.style.width = on.offsetWidth + "px"; } else l.style.display = "none";
    this.$$(".tile .seg,.dmode .seg,.zseg").forEach((g) => { const b = g.querySelector("button.on"), q = g.querySelector(".lens"); if (!q) return; if (!b || !b.offsetWidth) { q.style.display = "none"; return; } q.style.display = ""; q.style.left = b.offsetLeft + "px"; q.style.width = b.offsetWidth + "px"; });
    const tl = this.$(".tablens"), t0 = this.$(".tab.on"); tl.style.display = t0 ? "" : "none"; if (t0 && t0.offsetWidth) { tl.style.left = t0.offsetLeft + "px"; tl.style.width = t0.offsetWidth + "px"; }
  }
  _hasCare() { return CARE.some(([, s]) => this.ok(s)) || this._runs().length > 0 || this.ok("total_area"); }
  _setTab(t) { this._tab = t; if (this._phone) this._ptab = t; this._applyTabs(); this._update(true); this._seat(); }
  _setPtab(t) { this._ptab = t; this._tab = t; this._applyTabs(); this._update(true); this._seat(); }
  _applyTabs() {
    const scr = this.$(".screen"), care = this._hasCare(), t = this.t, TABS = ["mow", "map", "schedule", "history", "care", "settings"];
    if (!TABS.includes(this._tab)) this._tab = "mow";
    if (!TABS.includes(this._ptab)) this._ptab = "mow";
    if (!care && this._tab === "care") this._tab = "settings";
    if (!care && this._ptab === "care") this._ptab = "mow";
    const tab = this._phone ? this._ptab : this._tab;
    TABS.forEach((k) => scr.classList.toggle("tab-" + k, k === tab));
    TABS.forEach((k) => scr.classList.toggle("pt-" + k, this._phone && k === this._ptab));
    this.$$(".ptabs button").forEach((b) => { b.classList.toggle("on", b.dataset.tab === tab); b.setAttribute("aria-selected", b.dataset.tab === tab); b.textContent = t["tab_" + b.dataset.tab]; b.classList.toggle("hidden", b.dataset.tab === "care" && !care); });
    this.$$(".tabbar .tab").forEach((b) => { const on = b.dataset.ptab === this._ptab; b.classList.toggle("on", on); b.toggleAttribute("aria-current", on); b.querySelector("span").textContent = t["tab_" + b.dataset.ptab]; b.classList.toggle("hidden", b.dataset.ptab === "care" && !care); });
    const sb = this.$(".setb"); sb.setAttribute("aria-label", t.tab_settings); sb.classList.toggle("on", this._ptab === "settings");
    this.$(".ptitle").textContent = t["tab_" + tab]; this.$(".ptabs").setAttribute("aria-label", t.panels);
    if (this._W && !this._phone && this._W / this._H < 1.05 && this._ptMap !== (tab === "map")) { this._ptMap = tab === "map"; this._layout(); } // portrait: the Map tab takes the cards' row
    else if (this._W) this._slot();
    this._fitUnder(); this._fade();
  }
  _fade(p = this.$$(".pane").find((e) => e.offsetWidth)) { // folded Duo: the edge with more to scroll to fades, so no line of text is cut across
    if (!p) return; const c = this.$(".screen").classList.contains("cover"); p.classList.toggle("ft", c && p.scrollTop > 2); p.classList.toggle("fb", c && p.scrollTop + p.clientHeight < p.scrollHeight - 2);
  }

  // ---------- state ----------
  _phase() {
    if (!this.online) return "offline";
    const m = this.sv("mower"), s = this.sv("status");
    if (m === "error" || s === "error") return "error";
    const known = ["mowing", "paused", "returning", "docked", "idle"];
    let p = known.includes(m) ? m : known.includes(s) ? s : s === "charging" ? "docked" : "idle";
    if (p === "docked" && (this.sv("charging_state") === "charging" || s === "charging")) p = "charging";
    return p;
  }
  get _day() { const t = this._cfg && this._cfg.theme; return t === "day" || (t !== "evening" && !!this._hass && !!this._hass.themes && this._hass.themes.darkMode === false); }
  _pos() { const p = this.st("position"); if (!p || !p.attributes) return null; const { x, y, a } = p.attributes; return Number.isFinite(+x) && Number.isFinite(+y) && x !== null && y !== null ? { x: +x, y: +y, a: +a || 0 } : null; }
  _zoneAt(pos) { return pos && this._M ? this._M.zones.find((z) => inPoly(pos.x, pos.y, z.poly)) : null; }
  _taskZones() { const z = this.attr("task", "zones"); return Array.isArray(z) ? z.map(String) : []; }
  _zname(id) { const z = this._M && this._M.zones.find((q) => String(q.id) === String(id)); return z ? z.name : String(id); }
  _canStart(ph = this._phase()) { return this.online && !!(this.feat & F_START) && ["docked", "charging", "idle", "paused"].includes(ph); }
  _prog() { // the mower's task progress; without it, an estimate (≈) from the trail: lane length × the 22 cm cut over the area of the task
    this._progEst = false;
    if (this.ok("progress")) return Math.max(0, Math.min(100, this.num("progress")));
    if (!["mowing", "paused", "returning"].includes(this._phase()) || !this._M) return null;
    let mm = 0; for (const l of this._trailPts()) for (let i = 1; i < l.length; i++) mm += Math.hypot(l[i][0] - l[i - 1][0], l[i][1] - l[i - 1][1]);
    const ids = this._taskZones(), zs = this._M.zones.filter((z) => ids.includes(String(z.id))), area = zs.length ? zs.reduce((a, z) => a + z.area, 0) : this._M.area;
    if (!(mm > 0) || !(area > 0)) return null;
    this._progEst = true; return Math.min(99, mm * CUT_MM / 1e6 / area * 100);
  }
  _pctText(v) { return `${this._progEst ? "≈ " : ""}${Math.round(v)} %`; }
  _zn(n) { return n === 1 ? this.t.zone_1 : fill(this.t.zones_n, { n }); }
  _zonesText(ids) { const t = this.t; return ids.length === 1 ? this._zname(ids[0]) : fill(t.zones_n, { n: ids.length }); }

  _update(force) {
    if (!this._root || !this._cfg) return;
    const scr = this.$(".screen"), t = this.t, on = this.online;
    Object.keys(this._pend).forEach((k) => { if (this._pend[k].used !== this._used) delete this._pend[k]; });
    const day = this._day; if (scr.classList.contains("day") !== day) { scr.classList.toggle("day", day); if (this._W) { this._layout(); force = true; } }
    const care = this._hasCare(); if (care !== this._care) { this._care = care; this._applyTabs(); }
    const ph = this._phase();
    if (!this._canStart(ph) || !this._M) this._sel = [];
    // header
    this.$(".eyebrow").textContent = [this.$(".screen.cover") ? "" : t.eye, this.attr("mower", "friendly_name")].filter(Boolean).join(" · "); // folded: just the robot's name
    const ttl = this.$(".ttl"); ttl.textContent = t["s_" + ph]; ttl.classList.toggle("err", ph === "error");
    const sub = this.$(".sub"); sub.textContent = this._subline(ph); sub.classList.toggle("err", ph === "error");
    this.$(".sub2").textContent = this._subline2(ph);
    this._dockBar(ph);
    this._dockSet(ph);
    this._hero(ph);
    this._conditions(ph);
    this._mapPane(ph, force);
    this._popRender(ph);
    this._settings(); this._schedule(); this._carePane(); this._history();
    this._lcol(ph); this._ready(ph); this._glance(ph); this._quick(ph); this._mowPane(ph); this._layers(); this._mapList(ph);
    this._meBar(ph); this._dialog(ph);
    this.$$("[data-pk]").forEach((b) => { const p = !!this._pend[b.dataset.pk]; b.classList.toggle("sending", p); b.toggleAttribute("aria-busy", p); });
    this._seat();
    if (this._W) { const k = [this.$(".lcol").offsetHeight, this.$(".hchips").offsetHeight, this.$(".dock").offsetHeight, this._duo && [this.$(".halerts").offsetHeight, this.$(".opts").offsetHeight, scr.classList.contains("solo")]].join(); // the cards or the chips changed height: place them again
      if (this._secK !== undefined && k !== this._secK) { cancelAnimationFrame(this._secR); this._secR = requestAnimationFrame(() => { this._layout(); this._update(true); }); } this._secK = k; }
  }
  _runHead(ph) { // a run's subtitle, as the mockup: the zone, the cutting height, the mode; null when none of them is known
    if (!["mowing", "paused", "returning"].includes(ph)) return null;
    const z = this._zoneAt(this._pos()), tz = this._taskZones(), p = [z ? z.name : tz.length ? this._zonesText(tz) : null, this._hgtTxt(), this._modeTxt()].filter(Boolean);
    return p.length > 1 ? p.join(" · ") : null;
  }
  _subline(ph) {
    const t = this.t, rh = this._runHead(ph); if (rh && ph !== "returning") return rh;
    if (ph === "offline") return t.sub_offline;
    if (ph === "error") { const ac = this.attr("problem", "active"), d = this.attr("error_code", "description") || (Array.isArray(ac) && ac[0] && ac[0].name ? nice(ac[0].name) : null), c = this.sv("error_code"); return d || (BAD.has(c) || c === "0" ? t.err_check : /^\d+$/.test(c) ? fill(t.err_code, { c }) : nice(c)); }
    const z = this._zoneAt(this._pos()), parts = [];
    if (ph === "mowing" || ph === "paused") {
      const tz = this._taskZones(); parts.push(z ? z.name : tz.length ? this._zonesText(tz) : t.whole);
      { const pg = this._prog(); if (pg != null) parts.push(this._pctText(pg)); }
      if (this.ok("mowed_area")) parts.push(`${this.n(this.num("mowed_area"))} m²`);
      if (this.ok("remaining_time") && ph === "mowing") parts.push(fill(t.left, { n: Math.round(this.num("remaining_time")) }));
      return parts.join(" · ");
    }
    if (ph === "returning") return [t.sub_back, z && z.name].filter(Boolean).join(" · ");
    if (this.sv("a_cold") === "on") return [t.cold, t.s_charging_paused].join(" · ");
    if (ph === "charging") return t.sub_charging;
    if (ph === "idle") return t.sub_idle;
    return [t.sub_ready, this._M && fill(t.garden_sum, { z: this._zn(this._M.zones.length), a: this.n(this._M.area) })].filter(Boolean).join(" · ");
  }
  _hfmt(v, u) { return u === "mm" ? `${this.n(v / 10, 1)} cm` : `${this.n(v, 1)}${u ? " " + u : ""}`; } // the cutting height in cm, as the mower's app writes it
  _hgtTxt() { const e = this._setEnt("height"), s = e && this._hass && this._hass.states[e]; return s && !BAD.has(s.state) && Number.isFinite(+s.state) ? this._hfmt(+s.state, (s.attributes || {}).unit_of_measurement) : null; }
  _modeTxt() { const e = this._setEnt("mode"), s = e && this._hass && this._hass.states[e]; return s && !BAD.has(s.state) ? this.t["m_" + s.state] || nice(s.state) : null; }
  _subline2(ph) {
    const t = this.t, out = [];
    if (ph === "offline" || this._runHead(ph)) return ""; // a run: the height and the mode are on the first line
    if (this._modeTxt()) out.push(this._modeTxt());
    if (this._hgtTxt()) out.push(this._hgtTxt());
    const nx = ["docked", "charging", "idle"].includes(ph) && this._nextRun(); if (nx) out.push(fill(t.next_run, { d: t["d_" + nx[0]], t: nx[1] }));
    return out.join(" · ");
  }
  _primary(ph) {
    const t = this.t;
    if (ph === "mowing" || ph === "returning") return ["pause", t.pause, "pause"];
    if (ph === "paused") return ["resume", t.resume, "play"];
    return ["start", t.start, "play"];
  }
  _dockBar(ph) {
    const t = this.t, on = this.online, f = this.feat, scr = this.$(".screen");
    const [kind, label, icon] = this._primary(ph), st = this.$(".start"), all = f & (F_START | F_PAUSE | F_DOCK), none = !all, part = !none && all !== (F_START | F_PAUSE | F_DOCK), off = on && none;
    const showPrimary = off || (kind === "pause" ? !!(f & F_PAUSE) : !!(f & F_START)); // commands off in the add-on: the bar stays, every control in it inert
    st.classList.toggle("hidden", !showPrimary);
    st.querySelector("b").textContent = label; st.querySelector(".orb").innerHTML = svg(off ? "lock" : icon, 20, "width:18px;height:18px");
    const sm = ph === "mowing" ? [this._zoneAt(this._pos())?.name, ((pg) => pg != null && this._pctText(pg))(this._prog())].filter(Boolean).join(" · ") || t.s_mowing
      : ph === "returning" ? t.sub_back : ph === "paused" ? t.s_paused : this._sel.length ? `${this._zonesText(this._sel)} · ${this.n(this._selArea())} m²` : t.whole;
    st.querySelector("small").textContent = off ? t.cmd_off_s : sm;
    st.disabled = !on || off || (kind === "start" && !this._canStart(ph)) || (kind === "resume" && !this._canStart(ph)); ariaDis(st, st.disabled);
    st.setAttribute("aria-label", `${label}: ${off ? t.cmd_off : sm}`); st.title = off ? t.cmd_off : "";
    const busy = ["mowing", "paused", "returning", "idle", "error"].includes(ph);
    const sb = this.$('[data-act="stop"]'), db = this.$('[data-act="dock"]');
    sb.classList.toggle("hidden", !(f & F_START)); sb.disabled = !on || !busy; sb.setAttribute("aria-label", t.stop); ariaDis(sb, sb.disabled);
    db.classList.toggle("hidden", !off && !(f & F_DOCK)); db.disabled = !on || off || ["docked", "charging", "returning"].includes(ph); db.setAttribute("aria-label", off ? `${t.dock}: ${t.cmd_off}` : t.dock); ariaDis(db, db.disabled); db.title = off ? t.cmd_off : "";
    scr.classList.toggle("cmdoff", off); scr.classList.toggle("cmdpart", on && part);
    this.$(".cmdnote span").textContent = none ? t.cmd_off : t.cmd_part;
    this.$(".dock").setAttribute("aria-label", t.controls);
  }
  _selArea() { return this._sel.reduce((s, id) => s + (this._M.zones.find((z) => z.id === id)?.area || 0), 0); }

  // ---------- clicks ----------
  _click(ev) {
    const hp0 = this._hpop;
    if (this._hpop && !ev.target.closest(".hpop,.hp")) { this._hpop = null; this._update(); } // a tap anywhere else closes the part's detail
    if ((this._rk || this._qn || this._wnote) && !ev.target.closest(".rc,.rbub,.wxb,.zgo,.zseg,.wd")) { this._rk = this._qn = this._wnote = null; this._update(); }
    if (ev.target.closest(".garden.live")) { this._setTab("map"); return; } // the live view is a picture: a tap opens the map
    let b = ev.target.closest("[data-act]"); if (!b || b.disabled) return;
    const E = this._e, mower = { entity_id: E.mower }, ph = this._phase();
    switch (b.dataset.act) {
      case "primary": {
        const [kind] = this._primary(ph);
        if (kind === "pause") { if (this.feat & F_PAUSE) this.call("pause", "lawn_mower", "pause", {}, mower); }
        else if (this._canStart(ph)) { this._dlg = kind === "resume" ? { kind: "resume" } : this._sel.length ? { kind: "zones", zones: this._sel.slice() } : { kind: "whole" }; this._update(); this._focusDlg(); }
        break;
      }
      case "mowzones": if (this._sel.length && this._canStart(ph)) { this._dlg = { kind: "zones", zones: this._sel.slice() }; this._update(); this._focusDlg(); } break;
      case "stop": if ((this.feat & F_START) && this.online && ["mowing", "paused", "returning", "idle", "error"].includes(ph)) { this._dlg = { kind: "stop" }; this._update(); this._focusDlg(); } break; // Stop locks the mower behind its PIN: ask first
      case "find": if ((this.feat & F_START) && this.online) this._cmd("find", { action: "find" }); break;
      case "rainmow": if (this._canStart(ph) && this._rainHold()) { this._dlg = { kind: "rain" }; this._update(); this._focusDlg(); } break;
      case "dock": if (this.feat & F_DOCK) this.call("dock", "lawn_mower", "dock", {}, mower); break;
      case "unsel": this._sel = []; this._pop = null; this._update(true); break;
      case "zinfo": if (this._sel.length) { this._pop = { kind: "zone", id: this._sel[this._sel.length - 1] }; this._update(true); } break;
      case "popx": this._pop = null; this._update(true); break;
      case "zmow": { const z = this._M && this._M.zones.find((q) => String(q.id) === b.dataset.z); if (z && this._canStart(ph)) { this._pop = null; this._dlg = { kind: "zones", zones: [z.id] }; this._update(); this._focusDlg(); } break; }
      case "zin": case "zout": case "zfit": this._zoomBtn(b.dataset.act); break;
      case "wmap": this._wifiOn = !this._wifiOn; this._update(); break;
      case "lpath": this._noPath = !this._noPath; this._update(true); break;
      case "lnogo": this._ngOn = !this._ngOn; this._update(true); break;
      case "m3d": this._m3Open(); break;
      case "m3x": this._m3Close(); break;
      case "play": this._play(); break;
      case "solomow": if (this._canStart(ph)) { const m = b.dataset.m, l = m === "edges" ? this._edgeList() : this._spotList(); if (l.length) { this._dlg = { kind: m, [m]: l }; this._update(); this._focusDlg(); } } break;
      case "act": this._action(b.dataset.k, ph); break;
      case "plan": this._planTap(b.dataset, ph); break;
      case "mapi": this._mapTool(b.dataset, ph); break;
      case "dlg-no": this._dlg = null; this._update(); break;
      case "dlg-ok": {
        const d = this._dlg; this._dlg = null;
        if (d && d.kind === "ask") { if (this.online && (!d.start || this._canStart(ph))) d.run(); this._update(true); break; }
        if (d && d.kind === "stop") { if ((this.feat & F_START) && this.online) this._cmd("stop", { action: "stop" }); this._update(true); break; } // the add-on's commands switch also gates its MQTT commands
        if (!d || !this._canStart(ph)) { this._update(); break; }
        if (d.kind === "rain") { this.call("start", "mqtt", "publish", { topic: "mower_local/command/mow_despite_rain", payload: "PRESS" }); this._update(true); break; }
        if (d.kind === "zones") { if (this._cmd("start", { action: "mow_zones", zones: d.zones })) this._sel = []; }
        else if (d.kind === "edges") this._cmd("start", { action: "mow_edges", edges: d.edges }); // the add-on's mow_edges: [zone, contour] pairs from the garden config
        else if (d.kind === "spots") this._cmd("start", { action: "mow_spots", spots: d.spots });
        else this.call("start", "lawn_mower", "start_mowing", {}, mower);
        this._update(true); break;
      }
      case "rchip": this._rk = this._rk === b.dataset.k ? null : b.dataset.k; this._update(); break;
      case "gotab": if (b.dataset.k) this._upart = b.dataset.k; this._hpop = null; if (this._phone) this._setPtab(b.dataset.tab); else this._setTab(b.dataset.tab); break;
      case "wday": { // the newest run's path is the one the card holds: that day replays on the map
        const d = this._week()[+b.dataset.d], last = this._sortedRuns()[0]; if (!d || !d.runs.length) break;
        this._wsel = +b.dataset.d; this._wnote = null;
        if (["mowing", "paused", "returning"].includes(ph)) this._wnote = this.t.wk_busy;
        else if (!last || !d.runs.some((r) => r.start === last.start) || this._trailPts().reduce((a, l) => a + l.length, 0) < 20) this._wnote = this.t.wk_old; // counted here: the map (and _tn) may not be drawn on this tab
        else { this._stopPlay(); if (this._phone) this._setPtab("map"); else if (this._tab !== "map") this._setTab("map"); this._scrub = 0; this._play(); }
        this._update(); break;
      }
      case "zpick": { this._zGo(+b.dataset.i); const g = this.$(".quick .zgo"); if (!g || g.disabled) break; b = g; } // a tap on a tile picks it, then asks as the Mow button does
      // falls through
      case "qmow": { // the picker's one action: the whole garden, the focused zone, its edges, or the spot
        const q = b.dataset.q, f = this.feat, t = this.t, id = +b.dataset.v;
        const why = !(f & F_START) ? (f & (F_PAUSE | F_DOCK) ? t.cmd_part : t.cmd_off) : null;
        if (why) { this._qn = why; this._update(); break; } // shown, never sent
        if (!this._canStart(ph)) break;
        if (q === "all") { this._dlg = { kind: "whole" }; this._update(); this._focusDlg(); break; }
        const z = q !== "spots" && this._M.zones.find((x) => x.id === id), ed = q === "edges" ? this._edgeList().filter((e) => e[0] === id) : [];
        this._dlg = q === "zone" && z ? { kind: "zones", zones: [z.id] } : q === "edges" && ed.length ? { kind: "edges", edges: ed } : q === "spots" && this._spotList().includes(id) ? { kind: "spots", spots: [id] } : null;
        if (this._dlg) { this._update(); this._focusDlg(); } break;
      }
      case "zmode": {
        const m = b.dataset.m, miss = m === "edges" && !this._edgeList().length ? this.t.q_no_edges : m === "spots" && !this._spotList().length ? this.t.q_no_spots : null;
        if (miss) { this._qn = miss; this._update(); break; }
        if (m !== this._zm) { const cur = this._zItems()[this._zi || 0]; this._zm = m; const i = cur ? this._zItems().findIndex((q) => q.id === cur.id) : -1; this._zi = Math.max(0, i); this._qn = null; this._update(); }
        break;
      }
      case "pins": { // a tap on the mower shows its part markers and opens the part under the finger; the same part again, or the keyboard, puts them away
        const k = ev.detail ? this._partAt(ev.clientX, ev.clientY) : null;
        if (k && !(this._pins && (!hp0 || hp0 === k))) { this._pins = true; this._hpop = k; } else { this._pins = !this._pins; this._hpop = null; }
        this._update(); break; }
      case "upart": this._upart = this._upart === b.dataset.k ? null : b.dataset.k; this._update(); break; // Care: the part tapped lights up on the photo
      case "gopart": this._upart = b.dataset.k; if (this._phone) this._setPtab("care"); else this._setTab("care"); break;
      case "hpop": this._hpop = this._hpop === b.dataset.k ? null : b.dataset.k; this._update(); break;
      case "tog": { const e = b.dataset.e; this.call("set:" + e, "switch", b.getAttribute("aria-checked") === "true" ? "turn_off" : "turn_on", {}, { entity_id: e }); break; }
      case "num": { const e = b.dataset.e; this.call("set:" + e, "number", "set_value", { value: +b.dataset.v }, { entity_id: e }); break; }
      case "opt": { const e = b.dataset.e; if (b.dataset.o !== this.sv(e)) this.call("set:" + e, "select", "select_option", { option: b.dataset.o }, { entity_id: e }); break; }
    }
  }
  _focusDlg() { const b = this.$('.dlg [data-act="dlg-ok"]'); if (b) b.focus({ preventScroll: true }); }
  _dialog(ph) {
    const t = this.t, d = this._dlg, scr = this.$(".screen"), box = this.$(".dlg");
    if (d && (d.kind === "ask" ? !this.online || (d.start && !this._canStart(ph)) : d.kind === "stop" ? !this.online || !["mowing", "paused", "returning", "idle", "error"].includes(ph) : !this._canStart(ph) || (d.kind === "resume" && ph !== "paused") || (d.kind === "rain" && !this._rainHold()))) this._dlg = null; // the state moved under the dialog
    scr.classList.toggle("has-dlg", !!this._dlg);
    if (!this._dlg) { box.innerHTML = ""; delete box.dataset.h; return; }
    let h3, p;
    if (d.kind === "ask") { h3 = d.h; p = d.p; }
    else if (d.kind === "zones") { h3 = fill(t.dlg_zones, { z: this._zonesText(d.zones) }); p = d.zones.map((id) => this._zname(id)).join(" · ") + ` · ${this.n(d.zones.reduce((s, id) => s + (this._M.zones.find((z) => z.id === id)?.area || 0), 0))} m².`; }
    else if (d.kind === "resume") { h3 = t.dlg_resume; p = this._subline(ph) + "."; }
    else if (d.kind === "stop" || d.kind === "rain") { h3 = t["dlg_" + d.kind]; p = t["dlg_" + d.kind + "_p"]; }
    else if (d.kind === "edges") { h3 = t.dlg_edges; p = [...new Set(d.edges.map((q) => this._zname(q[0])))].join(" · ") + "."; }
    else if (d.kind === "spots") { h3 = t.dlg_spots; const sp = (this._G && this._G.spots) || []; p = d.spots.map((id) => { const o = sp.find((q) => q && q.id === id); return (o && o.name) || `${t.r_spot} ${id}`; }).join(" · ") + "."; }
    else { h3 = t.dlg_whole; p = this._M ? fill(t.garden_sum, { z: this._zn(this._M.zones.length), a: this.n(this._M.area) }) + "." : ""; }
    const ask = d.kind === "ask", stop = d.kind === "stop" || (ask && d.danger), q = stop || d.kind === "rain" || (ask && !d.start) ? "" : " " + t.dlg_q;
    const html = `<h3>${esc(h3)}</h3><p>${esc(p)}${esc(q)}</p><div class="bt"><button class="lg" data-act="dlg-no">${esc(t.cancel)}</button><button class="lg tint${stop ? " danger" : ""}" data-act="dlg-ok">${esc(ask ? d.ok : stop ? t.stop : d.kind === "resume" ? t.resume : t.start)}</button></div>`;
    if (box.dataset.h !== html) { box.dataset.h = html; box.innerHTML = html; box.setAttribute("aria-label", h3); }
  }

  // ---------- map ----------
  // _SP/_PW: world mm <-> map-local px at zoom 1 (the zoom is a CSS transform on .map on top of this)
  _SP(x, y) { const A = this._A; return [(A[0] * x + A[2] * y + A[4]) / this._dpr, (A[1] * x + A[3] * y + A[5]) / this._dpr]; }
  _PW(sx, sy) { const [a, b, c, d, e, f] = this._A, X = sx * this._dpr - e, Y = sy * this._dpr - f, det = a * d - b * c; return [(d * X - c * Y) / det, (a * Y - b * X) / det]; }
  _tod() { // the photo's light from sun.sun; without it, the theme decides between day and evening
    const s = this._hass && this._hass.states && this._hass.states["sun.sun"], e = s && s.attributes ? +s.attributes.elevation : NaN;
    if (!Number.isFinite(e)) return this._day ? "day" : "dusk";
    return e > 10 ? "day" : e > -3 ? (s.attributes.rising ? "dawn" : "golden") : e > -9 ? "dusk" : "night";
  }
  _mapPane(ph, force) {
    const M = this._M, t = this.t, gd = this.$(".garden");
    gd.classList.toggle("nomap", !M); gd.classList.toggle("narrow", gd.clientWidth < 600);
    if (!M) { this.$(".setup").innerHTML = `<div><b>${esc(t.setup)}</b><br>${esc(t.setup2)}</div>`; return; }
    const top = this.$(".gtop"), inset = top.offsetHeight ? top.offsetTop + top.offsetHeight : 0;
    const map = this.$(".map"), W = gd.clientWidth, H = gd.clientHeight - this.$(".mfoot").offsetHeight - inset - (this._cover ? 84 : 0); if (!W || H <= 0) { this._mapKey = null; return; }
    const docked = ph === "docked" || ph === "charging", run0 = this._cover && gd.matches(".has-trail,.wifi-on"); // the replay bar or the Wi-Fi scale needs a row under the lawn
    const key = [W, H, inset, run0, gd.offsetLeft, gd.offsetTop, this._W, this._H, window.devicePixelRatio].join();
    if (key !== this._mapKey) {
      this._mapKey = key;
      let side = false; const m = 14, dpr = this._dpr = window.devicePixelRatio || 1;
      const fit = (rot, w = W, h = H, k = m) => Math.min((w - 2 * k) / (rot ? M.H : M.W), (h - 2 * k) / (rot ? M.W : M.H));
      let rot = fit(true) > fit(false) * 1.12, box = [0, inset, W, H];
      if (this._cover) { // folded Duo: the garden fills the screen; the lawn takes the place where it is largest: under the clock, under the title, or upright beside the title
        const b = H + inset, foot = run0 ? 64 : 0, y = Math.max(inset, 0);
        const best = [[0, Math.max(158, y), W], [0, Math.max(104, y), W - 78], [SIDE, Math.max(12, y), W - 78 - SIDE]].flatMap(([x, t, w], i) => [false, true].map((q) => { const h = b - t + (i === 2 ? 56 - foot : 0); return { q, i, box: [x, t, w, h], s: fit(q, w, h, 6) }; })).reduce((a, c) => (c.s > a.s * 1.02 ? c : a));
        rot = best.q; box = best.box; side = best.i === 2;
      }
      gd.classList.toggle("side", side); this.$(".state").classList.toggle("side", side);
      const PS = fit(rot, box[2], box[3], this._cover ? 6 : m), pw = (rot ? M.H : M.W) * PS, ph2 = (rot ? M.W : M.H) * PS;
      // world mm to device px; y up in the world, down on screen; a quarter turn when it fits better
      this._A = (rot ? [0, -PS, -PS, 0, M.maxY * PS, M.maxX * PS] : [PS, 0, 0, -PS, -M.minX * PS, M.maxY * PS]).map((v) => v * dpr);
      this._PS = PS; this._rot = rot;
      const mL = side ? box[0] + box[2] - pw : box[0] + (box[2] - pw) / 2, mT = box[1] + (box[3] - ph2) / 2;
      Object.assign(map.style, { width: pw + "px", height: ph2 + "px", left: mL + "px", top: mT + "px" });
      this._box = { mL, mT, pw, ph: ph2, gL: gd.offsetLeft, gT: gd.offsetTop, gw: W, gh: gd.clientHeight, key };
      const ov = this.$(".ov"); ov.setAttribute("width", pw); ov.setAttribute("height", ph2); ov.setAttribute("viewBox", `0 0 ${pw} ${ph2}`);
      this._labelsKey = null; this._lawnKey = null; this._sprKey = null; this._fzK = null;
      if (this._mv && !gd.classList.contains("live")) { const [sx, sy] = this._SP(this._mv.c[0], this._mv.c[1]), z = this._mv.z; this._vz = z; this._vx = W / 2 - mL - sx * z; this._vy = gd.clientHeight / 2 - mT - sy * z; this._mv = null; }
      this._clampView(); this._applyView(false);
    }
    if (gd.classList.contains("live")) this._fitZone(ph);
    if (!this._gesture) this._lawn(ph);
    this.$(".ov").setAttribute("aria-label", t.map_aria);
    map.classList.toggle("locked", !this._canStart(ph));
    // trail: positions seen while a task runs, cleared when a new one starts
    const pos = this._pos(), run = ["mowing", "paused", "returning"].includes(ph);
    if (run && !this._wasRun) { this._trail = []; if (this._playT || this._scrub != null) { this._stopPlay(); this._scrub = null; } } // a new task: the replay of the last one ends
    this._wasRun = run;
    if (run && pos) { const l = this._trail[this._trail.length - 1]; if (!l || Math.hypot(l[0] - pos.x, l[1] - pos.y) > 40) { this._trail.push([pos.x, pos.y]); if (this._trail.length > 20000) this._trail.shift(); } }
    this._overlay(ph, pos, docked);
    if (!this._gesture) this._drawTrail(ph);
    // footer: the replay, the hint or the selection callout, the zoom
    gd.classList.toggle("has-sel", this._sel.length > 0); gd.classList.toggle("one-sel", this._sel.length === 1);
    const co = this.$(".callout");
    if (this._sel.length) {
      const one = this._sel.length === 1 && M.zones.find((z) => z.id === this._sel[0]);
      co.querySelector("b").textContent = this._zonesText(this._sel);
      co.querySelector("small").textContent = one ? [`${this.n(this._selArea())} m²`, this._lastMowed(one.id)].filter(Boolean).join(" · ") : `${this.n(this._selArea())} m²`;
      co.querySelector(".go span").textContent = t.mow_zones; co.querySelector(".go").disabled = !this._canStart(ph);
      co.querySelector('[data-act="unsel"]').setAttribute("aria-label", t.clear); co.querySelector('[data-act="zinfo"]').setAttribute("aria-label", t.details);
    }
    const hint = this.$(".mhint");
    hint.innerHTML = this._canStart(ph) ? esc(t.hint) : `<b>${esc(this._zn(M.zones.length))}</b> · ${esc(this.n(M.area))} m²`;
    this.$$(".zb button").forEach((b) => b.setAttribute("aria-label", t[b.dataset.act]));
    this._scrubUi(ph);
    hint.style.visibility = ""; if (hint.scrollWidth > hint.clientWidth + 1) hint.style.visibility = "hidden"; // no room next to the replay: the map still answers taps
  }
  // the lawn photo and the trail canvases cover the card at zoom 1, else the part of it on screen, always at screen resolution
  _lawn(ph) {
    const B = this._box; if (!B || !this._A) return;
    const dpr = this._dpr, vz = this._vz, docked = ph === "docked" || ph === "charging", tod = this._tod();
    const x0 = (-B.gL - B.mL - this._vx - (this._sal || 0)) / vz, y0 = (-B.gT - B.mT - this._vy) / vz, w = (this._W + (this._sal || 0) + (this._sar || 0)) / vz, h = this._H / vz, ds = dpr * vz; // 0.5.3.2: the screen, side columns included
    const f = Math.max(1, (this._phone ? 26 : 34) / (640 * this._PS));
    const key = [x0.toFixed(1), y0.toFixed(1), w.toFixed(1), h.toFixed(1), ds, tod, this._day, docked, Object.keys(IMG).length, B.key].join();
    if (key === this._lawnKey) return; this._lawnKey = key; this._trailKey = null;
    const A = this._A.map((v) => v * vz); A[4] = (this._A[4] / dpr - x0) * ds; A[5] = (this._A[5] / dpr - y0) * ds;
    this._cvA = A; this._cvR = { w: Math.round(w * ds), h: Math.round(h * ds), ds };
    for (const cv of this.$$(".map canvas")) { Object.assign(cv.style, { left: x0 + "px", top: y0 + "px", width: w + "px", height: h + "px" }); cv.width = this._cvR.w; cv.height = this._cvR.h; }
    try { drawGarden(this.$(".lawn"), this._M, A, true, ds, docked, tod, f); } catch (e) { console.warn("mower-glass-card: map", e); }
  }
  _clampView() {
    const B = this._box; if (!B || this.$(".garden").classList.contains("live")) return; // the live view frames its zone
    if (this._vz <= 1.001) { this._vz = 1; this._vx = 0; this._vy = 0; return; }
    this._vz = Math.min(8, this._vz);
    const cw = B.pw * this._vz / 2, ch = B.ph * this._vz / 2; // the map's middle stays on screen
    this._vx = Math.max(-B.mL - cw, Math.min(B.gw - B.mL - cw, this._vx)); this._vy = Math.max(-B.mT - ch, Math.min(B.gh - B.mT - ch, this._vy));
  }
  // the live view: the zone the mower is in (else its task's first zone, else the whole garden) fills the slot
  _fitZone(ph) {
    const B = this._box, M = this._M; if (!B || !M) return;
    const run = ["mowing", "paused", "returning"].includes(ph), tz = this._taskZones(), z = run ? this._zoneAt(this._pos()) || M.zones.find((q) => tz.includes(String(q.id))) : null, k = [z ? z.id : "-", B.key].join();
    if (k === this._fzK) return; this._fzK = k;
    if (!z) { this._vz = 1; this._vx = this._vy = 0; this._applyView(false); return; }
    const pts = z.poly.map(([x, y]) => this._SP(x, y)), xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]), x0 = Math.min(...xs), y0 = Math.min(...ys), bw = Math.max(...xs) - x0 || 1, bh = Math.max(...ys) - y0 || 1;
    const zz = Math.max(1, Math.min(8, (B.gw - 24) / bw, (B.gh - 24) / bh));
    this._vz = zz; this._vx = B.gw / 2 - B.mL - (x0 + bw / 2) * zz; this._vy = B.gh / 2 - B.mT - (y0 + bh / 2) * zz; this._applyView(false);
  }
  _applyView(anim) {
    const map = this.$(".map"), z = this._vz;
    map.classList.toggle("anim", !!anim && !matchMedia("(prefers-reduced-motion: reduce)").matches);
    map.style.transform = z === 1 ? "" : `translate(${this._vx.toFixed(1)}px,${this._vy.toFixed(1)}px) scale(${z.toFixed(4)})`;
    map.style.setProperty("--iz", (1 / z).toFixed(4));
    this.$(".garden").classList.toggle("zoomed", z > 1.001);
  }
  _zoomAt(cx, cy, z, anim) { // cx, cy: a point on screen that stays put
    const B = this._box; if (!B) return;
    const gr = this.$(".garden").getBoundingClientRect(), gx = cx - gr.left - B.mL, gy = cy - gr.top - B.mT;
    const u = (gx - this._vx) / this._vz, v = (gy - this._vy) / this._vz; z = Math.max(1, Math.min(8, z));
    this._vx = gx - u * z; this._vy = gy - v * z; this._vz = z; this._clampView(); this._applyView(anim);
  }
  _typing(el) { const a = this._root.activeElement; return !!a && a.matches(".inp") && el.contains(a); } // never redraw a field under the finger
  _settle(ms = 140) { clearTimeout(this._setT); this._setT = setTimeout(() => { this._gesture = false; const ph = this._phase(); this._lawn(ph); this._drawTrail(ph); }, ms); }
  _gestures() {
    const gd = this.$(".garden"), pts = new Map(); let g0 = null;
    const skip = (ev) => gd.classList.contains("live") || (ev.target.closest && ev.target.closest(".pop,.mfoot,.gtop,.mebar"));
    const snap = () => { const p = [...pts.values()]; g0 = { vz: this._vz, vx: this._vx, vy: this._vy, p, d: p.length > 1 ? Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]) : 0, c: p.length > 1 ? [(p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2] : p[0] }; };
    gd.addEventListener("pointerdown", (ev) => { if (skip(ev) || !this._box) return; pts.set(ev.pointerId, [ev.clientX, ev.clientY]); if (pts.size === 1) this._moved = false; snap(); });
    gd.addEventListener("pointermove", (ev) => {
      if (!pts.has(ev.pointerId) || !g0) return; pts.set(ev.pointerId, [ev.clientX, ev.clientY]);
      const p = [...pts.values()];
      if (p.length === 1) {
        const dx = p[0][0] - g0.c[0], dy = p[0][1] - g0.c[1];
        if (!this._moved && Math.hypot(dx, dy) < 6) return;
        if (this._vz <= 1) return; // at full view a drag does nothing; taps stay taps
        if (!this._moved) { this._moved = true; try { gd.setPointerCapture(ev.pointerId); } catch (e) { /* not capturable: fine */ } }
        this._gesture = true; this._vx = g0.vx + dx; this._vy = g0.vy + dy; this._clampView(); this._applyView(false);
      } else if (p.length === 2 && g0.d) {
        const d = Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]), c = [(p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2];
        this._moved = true; this._gesture = true;
        this._vz = g0.vz; this._vx = g0.vx + c[0] - g0.c[0]; this._vy = g0.vy + c[1] - g0.c[1];
        this._zoomAt(c[0], c[1], g0.vz * d / g0.d, false);
      }
    });
    const up = (ev) => { if (!pts.delete(ev.pointerId)) return; if (pts.size) snap(); else { g0 = null; if (this._gesture) this._settle(); } };
    gd.addEventListener("pointerup", up); gd.addEventListener("pointercancel", up);
    gd.addEventListener("wheel", (ev) => {
      if (!this._box || skip(ev)) return; ev.preventDefault(); this._gesture = true;
      this._zoomAt(ev.clientX, ev.clientY, this._vz * Math.exp(-ev.deltaY * (ev.ctrlKey ? .01 : .0018)), false); this._settle(220);
    }, { passive: false });
  }
  _zoomBtn(k) { // around the middle of the map area
    const gr = this.$(".garden").getBoundingClientRect(), B = this._box; if (!B) return;
    if (k === "zfit") { this._vz = 1; this._clampView(); this._applyView(true); }
    else { const rb = this._robotXY && ["mowing", "returning"].includes(this._phase()) ? this._robotXY : null; // a moving mower is what you want to see closer
      if (rb && k === "zin") { const z = Math.min(8, this._vz * 1.6); this._vz = z; this._vx = B.gw / 2 - B.mL - rb[0] * z; this._vy = B.mT + B.ph / 2 - B.mT - rb[1] * z; this._clampView(); this._applyView(true); }
      else this._zoomAt(gr.left + B.gw / 2, gr.top + B.mT + B.ph / 2, this._vz * (k === "zin" ? 1.6 : 1 / 1.6), true); }
    this._gesture = true; this._settle(420);
  }

  // trail: lanes in mm; the add-on's whole trail when the card can fetch it, else the longer of the position sensor's last points and what the card saw
  _trailPts() {
    const P = (q) => (Array.isArray(q) ? [+q[0], +q[1]] : q && typeof q === "object" ? [+q.x, +q.y] : null), ok = (q) => q && Number.isFinite(q[0]) && Number.isFinite(q[1]);
    const lanes = (list) => {
      const out = []; let cur = [];
      for (const q0 of list) { const q = P(q0), l = cur[cur.length - 1];
        if (!ok(q) || (l && Math.hypot(q[0] - l[0], q[1] - l[1]) > 1500)) { if (cur.length > 1) out.push(cur); cur = ok(q) ? [q] : []; } else cur.push(q); }
      if (cur.length > 1) out.push(cur); return out;
    };
    const lv = this._live && Array.isArray(this._live.trail) ? this._live.trail : null;
    if (lv && lv.length) return lv.flatMap((sg) => lanes(sg && Array.isArray(sg.poly) ? sg.poly : []));
    const at = this.attr("position", "trail"), a = Array.isArray(at) ? at : [];
    return lanes(a.length >= this._trail.length ? a : this._trail);
  }
  _drawTrail(ph) {
    const R = this._cvR, A = this._cvA; if (!R || !A) return;
    const lanes = this._trailPts(), n = lanes.reduce((s, l) => s + l.length, 0), last = n ? lanes[lanes.length - 1].at(-1) : null;
    this._tn = n; this.$(".garden").classList.toggle("has-trail", n >= 20);
    const key = [this._lawnKey, n, last && last.join(), this._scrub, ph].join("|");
    if (key === this._trailKey) return; this._trailKey = key;
    const c = this.$(".cut").getContext("2d"), g = this.$(".trl").getContext("2d");
    for (const x of [c, g]) { x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, R.w, R.h); }
    let lim = this._scrub == null ? n : Math.max(2, Math.round(this._scrub * n)); const vis = [];
    for (const l of lanes) { if (lim < 2) break; vis.push(l.slice(0, lim)); lim -= l.length; }
    this._ghostAt = null;
    if (!vis.length) return;
    const S = (q) => [A[0] * q[0] + A[2] * q[1] + A[4], A[1] * q[0] + A[3] * q[1] + A[5]], K = Math.hypot(A[0], A[1]), ds = R.ds;
    // fresh cut: the blades lay the grass the way the mower drove, so lanes one way read light and the other way dark
    let u = [1, 0]; outer: for (const l of vis) for (let i = 1; i < l.length; i++) { const dx = l[i][0] - l[i - 1][0], dy = l[i][1] - l[i - 1][1], d = Math.hypot(dx, dy); if (d > 100) { u = [dx / d, dy / d]; break outer; } }
    const light = new Path2D(), dark = new Path2D(), all = new Path2D();
    for (const l of vis) {
      const p0 = S(l[0]); all.moveTo(...p0);
      for (let i = 1; i < l.length; i++) { const a = S(l[i - 1]), b = S(l[i]), dx = l[i][0] - l[i - 1][0], dy = l[i][1] - l[i - 1][1], dot = dx * u[0] + dy * u[1]; all.lineTo(...b);
        if (Math.abs(dot) < .6 * Math.hypot(dx, dy)) continue; // a turn between lanes leaves no stripe of its own
        const q = dot >= 0 ? light : dark; q.moveTo(...a); q.lineTo(...b); }
    }
    c.lineCap = "butt"; c.lineJoin = "round";
    c.lineWidth = Math.max(2 * ds, CUT_MM * 1.1 * K); c.strokeStyle = "rgba(255,255,210,.3)"; c.stroke(all);
    c.lineWidth = Math.max(1.6 * ds, CUT_MM * K); c.strokeStyle = "rgba(255,255,235,.62)"; c.stroke(light); c.strokeStyle = "rgba(0,22,0,.34)"; c.stroke(dark);
    // the route: a thin line, faint where it is old, bright at the mower
    const flat = vis.flatMap((l, i) => l.map((q, k) => [q, k === 0 && i > 0])), N = flat.length, step = Math.max(3, Math.ceil(N / 80));
    const tod = this._tod(), rgb = tod === "day" || tod === "dawn" ? "255,255,255" : "190,255,210";
    g.lineCap = "round"; g.lineJoin = "round"; g.lineWidth = Math.max(1 * ds, 40 * K);
    for (let s0 = 0; s0 < N - 1; s0 += step) {
      const pth = new Path2D(); pth.moveTo(...S(flat[s0][0]));
      for (let k = s0 + 1; k <= Math.min(N - 1, s0 + step); k++) flat[k][1] ? pth.moveTo(...S(flat[k][0])) : pth.lineTo(...S(flat[k][0]));
      const a = .025 + .55 * Math.pow(s0 / Math.max(1, N - 1), 6); g.strokeStyle = `rgba(${rgb},${a.toFixed(3)})`; g.stroke(pth);
    }
    if (this._scrub == null && !["mowing", "paused", "returning"].includes(ph)) { this._ghost(); return; } // a finished run: no bright head
    const tail = new Path2D(), from = Math.max(0, N - 40); tail.moveTo(...S(flat[from][0])); for (let k = from + 1; k < N; k++) flat[k][1] ? tail.moveTo(...S(flat[k][0])) : tail.lineTo(...S(flat[k][0]));
    g.save(); g.shadowColor = `rgba(${rgb},.9)`; g.shadowBlur = 8 * ds; g.strokeStyle = `rgba(${rgb},.85)`; g.lineWidth = Math.max(1.6 * ds, 70 * K); g.stroke(tail); g.restore();
    if (this._scrub != null) { const lv = vis[vis.length - 1], q = lv[lv.length - 1], p = lv[Math.max(0, lv.length - 3)]; this._ghostAt = { x: q[0], y: q[1], a: Math.atan2(q[1] - p[1], q[0] - p[0]) * 180 / Math.PI }; }
    this._ghost();
  }
  _scrubUi(ph) {
    const t = this.t, sc = this.$(".scrub"), b = sc.querySelector(".play"), r = sc.querySelector(".rng"), playing = !!this._playT;
    if (!this._rngOn) { this._rngOn = true; r.addEventListener("input", () => { this._stopPlay(); const v = +r.value / 1000; this._scrub = v >= .999 ? null : v; this._update(); }); }
    b.innerHTML = svg(playing ? "pause" : "play"); b.setAttribute("aria-label", playing ? t.pause_replay : t.play);
    r.setAttribute("aria-label", t.scrub); const v = this._scrub == null ? 1000 : Math.round(this._scrub * 1000); if (+r.value !== v) r.value = v;
    const runs = this._runs(), dur = ["mowing", "paused", "returning"].includes(ph) ? null : runs.length && +runs[0].minutes;
    sc.querySelector(".st").textContent = this._scrub == null ? (["mowing", "paused", "returning"].includes(ph) ? t.this_run : t.replay) : dur ? fill(t.minutes, { n: Math.round(this._scrub * dur) }) : `${Math.round(this._scrub * 100)} %`;
  }
  _stopPlay() { if (this._playT) { cancelAnimationFrame(this._playT); this._playT = null; } }
  _play() {
    if (this._playT) { this._stopPlay(); this._update(); return; }
    let f = this._scrub == null || this._scrub >= .99 ? 0 : this._scrub, t0 = performance.now(), f0 = f;
    const tick = (now) => { f = f0 + (now - t0) / 9000; if (f >= 1) { this._playT = null; this._scrub = null; this._update(); return; } this._scrub = f; this._update(); this._playT = requestAnimationFrame(tick); };
    this._playT = requestAnimationFrame(tick);
  }
  _ghost() {
    const gh = this.$(".ov .ghost"), q = this._ghostAt, im = this._img("mower-v2"); if (!q || !this._PS) { gh.innerHTML = ""; return; }
    const [sx, sy] = this._SP(q.x, q.y), [hx, hy] = this._SP(q.x + Math.cos(q.a * Math.PI / 180) * 100, q.y + Math.sin(q.a * Math.PI / 180) * 100), deg = Math.atan2(hy - sy, hx - sx) * 180 / Math.PI + 90;
    const L = Math.max(this._phone ? 26 : 34, 640 * this._PS), w = im ? L * im.width / im.height : L * .62;
    gh.innerHTML = `<g transform="translate(${sx.toFixed(1)},${sy.toFixed(1)}) rotate(${deg.toFixed(1)})" opacity=".9"><circle r="${(L * .9).toFixed(1)}" fill="none" stroke="#fff" stroke-width="1.5" stroke-dasharray="3 4"/>${im ? `<image href="${im.src}" x="${(-w / 2).toFixed(1)}" y="${(-L / 2).toFixed(1)}" width="${w.toFixed(1)}" height="${L.toFixed(1)}"/>` : ""}</g>`;
  }

  _obsList() {
    const src = this._live && Array.isArray(this._live.obstacles) ? this._live.obstacles : this._M ? this._M.obstacles : [];
    return src.map((o, i) => {
      const p = (o && Array.isArray(o.poly) ? o.poly : []).filter((v) => Array.isArray(v) && Number.isFinite(+v[0]) && Number.isFinite(+v[1])).map((v) => [+v[0], +v[1]]); if (!p.length) return null;
      const xs = p.map((v) => v[0]), ys = p.map((v) => v[1]);
      return { id: o.id ?? i + 1, type: o.type, poly: p, cx: (Math.min(...xs) + Math.max(...xs)) / 2, cy: (Math.min(...ys) + Math.max(...ys)) / 2, w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) };
    }).filter(Boolean);
  }
  _zstat() { // {zone id: state} of the running task
    const z = this._live && Array.isArray(this._live.zone_status) ? this._live.zone_status : this.attr("progress", "zones"), out = {};
    if (Array.isArray(z)) z.forEach((q) => { if (q && typeof q === "object" && q.id != null) out[String(q.id)] = String(q.state); });
    return out;
  }
  // the 3D map (config map3d: a URL, or media-source://media_source/local/... to keep it behind HA's login); fetched on the first open
  _m3Open() {
    const o = this.$(".m3d"), u = this._cfg && this._cfg.map3d, t = this.t; if (!o || !u) return;
    o.setAttribute("aria-label", t.m3d); o.querySelector(".m3t").textContent = t.m3d; o.querySelector('[data-act="m3x"]').setAttribute("aria-label", t.m3x);
    o.querySelector(".m3hint").textContent = t.m3d_hint; o.hidden = false; this._m3on = true;
    if (this._m3 === undefined) this._m3 = pointView(o.querySelector("canvas"));
    const msg = o.querySelector(".m3msg");
    if (!this._m3) { msg.textContent = t.m3d_gl; o.querySelector('[data-act="m3x"]').focus(); return; }
    this._m3.show(); o.querySelector("canvas").focus();
    if (this._m3.ready || this._m3Busy) return;
    this._m3Busy = true; msg.textContent = t.m3d_load;
    const V = this._m3, url = String(u).startsWith("media-source://") ? this._hass.callWS({ type: "media_source/resolve_media", media_content_id: String(u) }).then((r) => r.url) : Promise.resolve(String(u));
    url.then((x) => fetch(x)).then((r) => { if (!r.ok) throw new Error("HTTP " + r.status); return r.arrayBuffer(); })
      .then((b) => { V.set(parsePCD(b)); msg.textContent = ""; }).catch((e) => { console.warn("mower-glass-card: 3D map", e && e.message); msg.textContent = this.t.m3d_err; })
      .finally(() => { this._m3Busy = false; });
  }
  _m3Close() {
    const o = this.$(".m3d"); if (!o) return;
    o.hidden = true; this._m3on = false; if (this._m3) this._m3.stop();
    const b = [...this.$$(".m3btn")].find((e) => e.offsetParent); if (b) b.focus(); // the chip on a tablet, the round button on a phone
  }
  _wifiMap() { // the add-on's Wi-Fi coverage map: a grid in mm, row 0 at y0 going up, dBm or null per cell
    const w = (this._live && this._live.wifi_map) || this.attr("wifi_signal", "coverage_map");
    return w && Number.isFinite(+w.x0) && Number.isFinite(+w.y0) && +w.cell > 0 && +w.cols > 0 && Array.isArray(w.dbm) && w.dbm.length === w.cols * w.rows ? w : null;
  }
  _wifiLayer(M, P) { // heat of the signal, blurred, clipped to the lawn; revealed by a wave from the station when the Wi-Fi button is on
    const w = this._wifiMap(), gd = this.$(".garden"), on = !!(w && this._wifiOn), t = this.t, b = this.$(".zb .wbtn");
    gd.classList.toggle("has-wifi", !!w); gd.classList.toggle("wifi-on", on); b.setAttribute("aria-pressed", String(on));
    this.$(".wleg .wl").textContent = t.w_weak; this.$(".wleg .ws").textContent = t.w_strong;
    const key = w ? [w.at, w.cols, w.rows, this._A.join(), this._dpr, M.boundary.length].join() : "";
    if (key !== this._wifiKey) {
      this._wifiKey = key; cancelAnimationFrame(this._wifiRaf);
      const g = this.$(".ov .wifi"), clip = this.$("#mgWclip path");
      if (!w) { g.innerHTML = ""; this._wifiShown = false; this._wifiP = 0; return; }
      const hasB = M.boundary.length > 2; clip.setAttribute("d", hasB ? P(M.boundary) : "");
      if (hasB) g.setAttribute("clip-path", "url(#mgWclip)"); else g.removeAttribute("clip-path");
      const c = +w.cell, [ax, ay] = this._SP(0, 0), [bx, by] = this._SP(c, 0), px = Math.hypot(bx - ax, by - ay);
      this.$("#mgWblur feGaussianBlur").setAttribute("stdDeviation", (px * .45).toFixed(1));
      const cells = [], pts = [];
      w.dbm.forEach((v, i) => {
        const x = +w.x0 + (i % w.cols) * c, y = +w.y0 + Math.floor(i / w.cols) * c; pts.push([x, y], [x + c, y + c]);
        if (typeof v !== "number" || !(v < 0)) return;
        const h = Math.max(0, Math.min(1, (v + 80) / 30)) * 120; // -80 dBm red .. -50 green
        cells.push(`<path d="${P([[x - c * .1, y - c * .1], [x + c * 1.1, y - c * .1], [x + c * 1.1, y + c * 1.1], [x - c * .1, y + c * 1.1]])}" fill="hsl(${h.toFixed(0)} 85% 50%)"><title>${v} dBm</title></path>`);
      });
      // the wave starts at the station (where the signal is best, in practice), else the middle of the grid
      const [cx, cy] = M.dock ? this._SP(M.dock.x, M.dock.y) : this._SP(+w.x0 + w.cols * c / 2, +w.y0 + w.rows * c / 2);
      this._wifiR = Math.max(...pts.concat(M.boundary).map(([x, y]) => { const [sx, sy] = this._SP(x, y); return Math.hypot(sx - cx, sy - cy); })) * 1.12;
      const C = `cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}"`, rings = [0, 1, 2].map((i) => `<circle class="wring" ${C} r="0" opacity="0" fill="none" stroke="#c8f7ff" stroke-width="${i ? 1.5 : 3}" style="filter:drop-shadow(0 0 6px #6fe3ff)"/>`).join("");
      g.innerHTML = `<defs><radialGradient id="mgWfade"><stop offset=".8" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
        <mask id="mgWmask" maskUnits="userSpaceOnUse"><circle class="wm" ${C} r="0" fill="url(#mgWfade)"/></mask></defs>
        <g mask="url(#mgWmask)">${hasB ? `<path d="${P(M.boundary)}" fill="rgba(0,10,20,.25)"/>` : ""}<g filter="url(#mgWblur)" opacity=".6">${cells.join("")}</g></g>${rings}`;
      this._wifiP = 0; this._wifiShown = false;
    }
    if (on !== !!this._wifiShown) { this._wifiShown = on; this._wifiAnim(on); }
  }
  _wifiAnim(on) { // the mask grows from the station with three rings on its front; it shrinks back when turned off
    cancelAnimationFrame(this._wifiRaf);
    const g = this.$(".ov .wifi"), m = g.querySelector(".wm"), rings = [...g.querySelectorAll(".wring")]; if (!m) return;
    const R = this._wifiR || 0, from = this._wifiP || 0, to = on ? 1 : 0, still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const dur = (on ? 1300 : 600) * Math.abs(to - from), t0 = performance.now(), out = (x) => 1 - Math.pow(1 - x, 3);
    const step = (now) => {
      const k = still || !dur ? 1 : Math.max(0, Math.min(1, (now - t0) / dur)), p = from + (to - from) * (on ? out(k) : k * k);
      this._wifiP = p; m.setAttribute("r", (R * p).toFixed(1));
      rings.forEach((r, i) => {
        const q = on && !still ? Math.max(0, Math.min(1, (k - i * .14) / (1 - i * .14))) : 0;
        r.setAttribute("r", (R * out(q) * (1 - i * .06)).toFixed(1)); r.setAttribute("opacity", q > 0 && q < 1 ? ((1 - q) * [.95, .55, .35][i]).toFixed(2) : "0");
      });
      if (k < 1) this._wifiRaf = requestAnimationFrame(step);
    };
    this._wifiRaf = requestAnimationFrame(step);
  }
  _zprog(id) { // 0..100 for a zone of the running task, or null
    const sp = this.attr("progress", "stop_points"), s = Array.isArray(sp) && sp.find((q) => q && String(q.zone) === String(id));
    if (s && Number.isFinite(+s.progress) && s.progress !== null) return Math.round(Math.max(0, Math.min(100, +s.progress))); // the add-on gives percent
    const st = this._zstat()[String(id)]; if (st === "done") return 100;
    const cur = this._zoneAt(this._pos()); if (cur && String(cur.id) === String(id) && ["mowing", "paused"].includes(this._phase())) { const pg = this._prog(); if (pg != null) return Math.round(pg); }
    return null;
  }
  _lastMowed(id, short) {
    const r = this._runs().filter((x) => (Array.isArray(x.zones) && x.zones.length ? x.zones.map(String).includes(String(id)) : !x.mode || x.mode === "all_area")).sort((a, b) => (typeof a.start === "number" && typeof b.start === "number" ? b.start - a.start : String(b.start).localeCompare(String(a.start))))[0];
    if (!r) return ""; const d = new Date(r.start); return isNaN(d) ? "" : d.toLocaleDateString(this.lang, short ? { day: "numeric", month: "short" } : { weekday: "short", day: "numeric", month: "short" });
  }
  _overlay(ph, pos, docked) {
    const M = this._M, PS = this._PS, t = this.t; if (!PS) return;
    const P = (poly, close = true) => "M" + poly.map(([x, y]) => this._SP(x, y).map((v) => v.toFixed(1)).join(",")).join("L") + (close ? "Z" : "");
    this._wifiLayer(M, P);
    this.$(".garden").classList.toggle("has-m3d", !!(this._cfg && this._cfg.map3d));
    const dark = false; // 0.5.1: the map is always the sunlit garden, no headlight beams
    // the way home while it returns
    const tr = this.$(".ov .trail");
    tr.innerHTML = ph === "returning" && pos && M.dock ? `<path class="route" d="${P([[pos.x, pos.y], [M.dock.x, M.dock.y]], false)}"/>` : "";
    // zones: the task's zones, finished ones, the selection
    const task = ["mowing", "paused", "returning"].includes(ph) ? this._taskZones() : [], zs = this._zstat();
    this.$(".ov .sels").innerHTML = M.zones.filter((z) => zs[String(z.id)] === "done" && !this._sel.includes(z.id)).map((z) => `<path class="zdone" d="${P(z.poly)}"/>`).join("")
      + M.zones.filter((z) => zs[String(z.id)] === "queued" && !this._sel.includes(z.id)).map((z) => `<path class="zq" d="${P(z.poly)}"/>`).join("")
      + M.zones.filter((z) => (task.includes(String(z.id)) || zs[String(z.id)] === "mowing") && !this._sel.includes(z.id)).map((z) => `<path class="cur" d="${P(z.poly)}"/>`).join("")
      + this._sel.map((id) => M.zones.find((z) => z.id === id)).filter(Boolean).map((z) => `<path class="sel" d="${P(z.poly)}"/>`).join("")
      + ((fz) => (fz && this.online && !task.length && !this._sel.includes(fz.id) ? `<path class="zf${this._zm === "edges" ? " ze" : ""}" d="${P(fz.poly)}"/>` : ""))(this._zFocusZone())
      + (this._ngOn ? [...M.nogo.map((q) => P(q)), ...M.walls.map((q) => P(q, false))].map((d) => `<path class="ngo" d="${d}"/>`).join("") : "") // the No-go zones layer
      + M.spots.map((q) => `<path class="spt" d="${P(q)}"/>`).join("") + M.points.map((q) => { const [x, y] = this._SP(+q.x, +q.y); return `<circle class="mpt" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="7"/>`; }).join("")
      + (this._me ? ((q) => (q.length > 1 ? `<path class="drf ${this._me.k}" d="${P(q, q.length > 2)}"/>` : `<circle class="drf" cx="${this._SP(...q[0])[0].toFixed(1)}" cy="${this._SP(...q[0])[1].toFixed(1)}" r="10"/>`))(this._mePts()) : "");
    // obstacles the mower met
    const obs = this._obsList(), r0 = this._phone ? 9 : 11;
    this.$(".ov .obs").innerHTML = obs.map((o) => { const [x, y] = this._SP(o.cx, o.cy);
      return `<g class="ob" data-id="${esc(o.id)}"><path d="${P(o.poly)}" fill="rgba(255,159,10,.18)" stroke="rgba(255,200,120,.8)" stroke-width="1"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r0 + 5}" fill="rgba(0,0,0,.28)" style="filter:blur(2px)"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r0}" fill="#ff9f0a" stroke="#fff" stroke-width="2"/><rect x="${(x - 1.3).toFixed(1)}" y="${(y - r0 * .5).toFixed(1)}" width="2.6" height="${(r0 * .62).toFixed(1)}" rx="1.3" fill="#fff"/><circle cx="${x.toFixed(1)}" cy="${(y + r0 * .42).toFixed(1)}" r="1.6" fill="#fff"/></g>`; }).join("");
    // the mower: a photo from above, turned to its heading, gliding between positions; on the station when docked
    const mw = this.$(".ov .mower"), fx = this.$(".ov .fx"); let at = !docked && this.online ? pos : null;
    if (docked && M.dock) at = { x: M.dock.x - 140 * Math.cos(M.dock.a * Math.PI / 180), y: M.dock.y - 140 * Math.sin(M.dock.a * Math.PI / 180), a: M.dock.a + 180 };
    if (at && (this.online || docked)) {
      const [sx, sy] = this._SP(at.x, at.y), [hx, hy] = this._SP(at.x + Math.cos(at.a * Math.PI / 180) * 100, at.y + Math.sin(at.a * Math.PI / 180) * 100);
      let deg = Math.atan2(hy - sy, hx - sx) * 180 / Math.PI + 90; if (this._deg != null) deg += Math.round((this._deg - deg) / 360) * 360; // turn the short way
      const err = ph === "error", moving = ["mowing", "returning"].includes(ph), L = Math.max(this._phone ? 26 : 34, 640 * PS), im = this._img("mower-v2"), w = im ? L * im.width / im.height : L * .62;
      const led = err ? "#ff453a" : ph === "mowing" ? "#5CF08A" : "#7CC4FF", sk = [L.toFixed(1), err, led, im && im.src, moving, dark].join();
      if (sk !== this._sprKey || !mw.firstChild) {
        this._sprKey = sk;
        mw.innerHTML = `<g>${err ? `<circle r="${(L * .85).toFixed(1)}" fill="rgba(255,69,58,.22)" stroke="#ff453a" stroke-width="2"/>` : ""}
          <ellipse cx="${(L * .08).toFixed(1)}" cy="${(L * .1).toFixed(1)}" rx="${(w * .62).toFixed(1)}" ry="${(L * .6).toFixed(1)}" fill="url(#mgShadow)"/>
          ${im ? `<image href="${im.src}" x="${(-w / 2).toFixed(1)}" y="${(-L / 2).toFixed(1)}" width="${w.toFixed(1)}" height="${L.toFixed(1)}"${err ? ' style="filter:sepia(1) saturate(6) hue-rotate(-50deg)"' : ""}/>` : `<rect x="${(-w / 2).toFixed(1)}" y="${(-L / 2).toFixed(1)}" width="${w.toFixed(1)}" height="${L.toFixed(1)}" rx="${(w * .4).toFixed(1)}" fill="${err ? "#ff5a4f" : "#f4f5f2"}"/>`}
          <circle cy="${(-L * .44).toFixed(1)}" r="${Math.max(1.6, L * .03).toFixed(1)}" fill="${led}"/></g>`;
        const still = matchMedia("(prefers-reduced-motion: reduce)").matches, R = L * 1.9;
        fx.innerHTML = moving ? `<g>${dark ? `<path d="M${(-w * .28).toFixed(1)},${(-L * .45).toFixed(1)}L${(-L * 1.05).toFixed(1)},${(-L * 2.9).toFixed(1)}L${(-L * .1).toFixed(1)},${(-L * 3.1).toFixed(1)}Z M${(w * .28).toFixed(1)},${(-L * .45).toFixed(1)}L${(L * 1.05).toFixed(1)},${(-L * 2.9).toFixed(1)}L${(L * .1).toFixed(1)},${(-L * 3.1).toFixed(1)}Z" fill="url(#mgBeam)" style="mix-blend-mode:screen"/>` : ""}
          <circle r="${(L * 1.5).toFixed(1)}" fill="url(#mgGlow)" opacity="${dark ? .8 : .45}"/>
          <g class="sweep"><path d="M0,0L${R.toFixed(1)},0A${R.toFixed(1)},${R.toFixed(1)} 0 0 0 ${(R * Math.cos(-.9)).toFixed(1)},${(R * Math.sin(-.9)).toFixed(1)}Z" fill="url(#mgSweep)" opacity="${dark ? .75 : .5}" style="mix-blend-mode:screen">${still ? "" : '<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="2.4s" repeatCount="indefinite"/>'}</path></g></g>` : "";
      }
      const jump = !this._at || Math.hypot(this._at[0] - sx, this._at[1] - sy) > 3000 * PS;
      for (const g of [mw.firstChild, fx.firstChild].filter(Boolean)) { g.style.transition = jump ? "none" : ""; g.style.transform = `translate(${sx.toFixed(1)}px,${sy.toFixed(1)}px) rotate(${deg.toFixed(1)}deg)`; }
      // the task's progress rides above the mower while it mows: a ring and the percentage, upright
      const pc = this.$(".ov .mpct"), pv = ["mowing", "paused"].includes(ph) ? this._prog() : null;
      if (pv != null) {
        const txt = this._pctText(pv), pw = txt.length * 7.6 + 34, py = -L * .95 - 30, k = [txt, Math.round(L)].join();
        if (pc.dataset.k !== k) { pc.dataset.k = k; const C = 2 * Math.PI * 6.5, cx = (-pw / 2 + 14).toFixed(1), cy = (py + 12).toFixed(1);
          // the inner group is rebuilt, the outer one keeps its transform, so the pill glides with the mower instead of jumping ahead
          if (!pc.firstChild) pc.innerHTML = "<g><g></g></g>";
          pc.firstChild.firstChild.innerHTML = `<rect x="${(-pw / 2).toFixed(1)}" y="${py.toFixed(1)}" width="${pw.toFixed(1)}" height="24" rx="12" fill="rgba(10,16,12,.72)" stroke="rgba(255,255,255,.28)"/>
            <circle cx="${cx}" cy="${cy}" r="6.5" fill="none" stroke="rgba(255,255,255,.22)" stroke-width="2.5"/>
            <circle cx="${cx}" cy="${cy}" r="6.5" fill="none" stroke="#5CF08A" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="${(C * pv / 100).toFixed(1)} ${C.toFixed(1)}" transform="rotate(-90 ${cx} ${cy})"/>
            <text x="${(-pw / 2 + 26).toFixed(1)}" y="${(py + 16.5).toFixed(1)}">${esc(txt)}</text>`; }
        pc.firstChild.style.transition = jump ? "none" : ""; pc.firstChild.style.transform = `translate(${sx.toFixed(1)}px,${sy.toFixed(1)}px)`;
      } else if (pc.dataset.k) { pc.dataset.k = ""; pc.innerHTML = ""; }
      this._at = [sx, sy]; this._deg = deg; this._robotXY = [sx, sy, L];
      const B = this._box; // zoomed in on a moving mower: follow it when it nears the edge
      if (B && moving && this._vz > 1 && !this._gesture) { const gx = B.mL + this._vx + sx * this._vz, gy = B.mT + this._vy + sy * this._vz;
        if (gx < B.gw * .2 || gx > B.gw * .8 || gy < B.gh * .2 || gy > B.gh * .75) { this._vx = B.gw / 2 - B.mL - sx * this._vz; this._vy = B.gh * .45 - B.mT - sy * this._vz; this._clampView(); this._applyView(true); this._settle(420); } }
    } else { mw.innerHTML = ""; fx.innerHTML = ""; this.$(".ov .mpct").innerHTML = ""; this.$(".ov .mpct").dataset.k = ""; this._sprKey = null; this._at = null; this._deg = null; this._robotXY = null; }
    // zone labels with their areas; the zone being mowed shows its progress, a finished one a tick
    const cur = ph === "mowing" ? this._zoneAt(pos) : null, lbls = this.$(".lbls");
    const prog = M.zones.map((z) => this._zprog(z.id)), key = [PS, this._sel.join("."), cur && cur.id, this._rot, this.lang, prog.join("."), JSON.stringify(zs)].join();
    if (key !== this._labelsKey) {
      this._labelsKey = key; lbls.innerHTML = "";
      M.zones.forEach((z, i) => {
        const [sx, sy] = this._SP(z.lx, z.ly), on = this._sel.includes(z.id), e = document.createElement("div"), done = zs[String(z.id)] === "done", pg = prog[i];
        e.className = "zl" + (on ? " on" : "") + (cur && cur.id === z.id ? " cur" : ""); e.style.left = sx + "px"; e.style.top = sy + "px";
        e.innerHTML = `${cur && cur.id === z.id ? "<i></i>" : done ? '<i class="ok"></i>' : ""}<span>${esc(z.name)}</span><small>${esc(this.n(z.area))} m²</small>${pg != null && !done && !(cur && cur.id === z.id) ? `<b class="pg">${pg} %</b>` : ""}`; // the zone being mowed: its % rides on the mower
        e.setAttribute("aria-label", `${z.name}, ${this.n(z.area)} m²${pg != null ? `, ${pg} %` : ""}${on ? ", " + t.selected : ""}`);
        lbls.appendChild(e);
        if (e.offsetWidth > 0) { const bw = this.$(".map").clientWidth; const hw = e.offsetWidth / 2 + 2; e.style.left = Math.max(hw, Math.min(bw - hw, sx)) + "px"; }
      });
      this._unclash(lbls);
    }
  }
  _unclash(lbls) { // labels that collide move apart vertically, inside the map
    const L = [...lbls.children], ph = this.$(".map").clientHeight;
    for (let pass = 0; pass < 8; pass++) {
      let moved = false;
      for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) {
        const a = L[i], b = L[j], ax = parseFloat(a.style.left), ay = parseFloat(a.style.top), bx = parseFloat(b.style.left), by = parseFloat(b.style.top);
        const ox = (a.offsetWidth + b.offsetWidth) / 2 + 4 - Math.abs(ax - bx), oy = (a.offsetHeight + b.offsetHeight) / 2 + 4 - Math.abs(ay - by);
        if (ox > 0 && oy > 0) { const s = by >= ay ? 1 : -1, d = oy / 2 + .5; a.style.top = Math.max(14, Math.min(ph - 14, ay - s * d)) + "px"; b.style.top = Math.max(14, Math.min(ph - 14, by + s * d)) + "px"; moved = true; }
      }
      if (!moved) break;
    }
  }
  // a tap on the map: the mower, an obstacle, else a zone (selected when the mower can start, else its sheet)
  _mapTap(ev) {
    if (this.$(".garden").classList.contains("live")) return;
    if (this._moved || !this._M || !this._A) return;
    if (this._me) { const r = this.$(".ov").getBoundingClientRect(), [x, y] = this._PW((ev.clientX - r.left) / this._vz, (ev.clientY - r.top) / this._vz); this._me.x = x; this._me.y = y; this._update(true); return; } // editing: a tap places the item
    const r = this.$(".ov").getBoundingClientRect(), vz = this._vz, lx = (ev.clientX - r.left) / vz, ly = (ev.clientY - r.top) / vz;
    const rb = this._robotXY; if (rb && Math.hypot(lx - rb[0], ly - rb[1]) * vz < Math.max(24, rb[2] * vz * .55)) { this._pop = { kind: "robot" }; this._update(true); return; }
    const ob = this._obsList().find((o) => { const [x, y] = this._SP(o.cx, o.cy); return Math.hypot(lx - x, ly - y) * vz < 20; });
    if (ob) { this._pop = { kind: "obs", id: ob.id }; this._update(true); return; }
    const [x, y] = this._PW(lx, ly), z = this._M.zones.find((q) => inPoly(x, y, q.poly));
    if (!z) { if (this._pop) { this._pop = null; this._update(true); } return; }
    this._zSpin(z.id);
    if (this._canStart()) { const i = this._sel.indexOf(z.id); i >= 0 ? this._sel.splice(i, 1) : this._sel.push(z.id); if (this._pop && this._pop.kind === "zone") this._pop = null; }
    else this._pop = { kind: "zone", id: z.id };
    this._update(true);
  }
  _popRender(ph) {
    const pop = this.$(".pop"), d = this._pop, t = this.t, M = this._M;
    let h3 = "", sub = "", rows = [], extra = "";
    if (d && d.kind === "robot") {
      const b = this.online ? this.num("battery") : null, cold = this.sv("a_cold") === "on", pos = this._pos(), z = this._zoneAt(pos), he = this._setEnt("height"), hs = he && this._hass.states[he];
      h3 = this.attr("mower", "friendly_name") || t.mower; sub = t["s_" + ph];
      if (b != null) rows.push([t.battery, `${Math.round(b)} %${cold ? " · " + t.cold : ph === "charging" ? " · " + t.s_charging : ""}`]);
      if (z) rows.push([t.zone, z.name]);
      if (pos && !["docked", "charging"].includes(ph)) rows.push([t.heading, `${Math.round(((pos.a % 360) + 360) % 360)}°`]);
      const dbm = +this.attr("task", "wifi_dbm"); if (Number.isFinite(dbm) && dbm < 0) rows.push([t.signal, `${dbm} dBm`]);
      if (hs && !BAD.has(hs.state)) rows.push([t.height, `${this.n(+hs.state, 1)} ${(hs.attributes || {}).unit_of_measurement || ""}`.trim()]);
      if (this.ok("direction")) { const v = this.sv("direction"); rows.push([t.pattern, t["dir_" + v] || nice(v)]); }
      if (this.ok("blades_left")) rows.push([t.blades, `${Math.round(this.num("blades_left"))} %`]);
    } else if (d && d.kind === "obs") {
      const o = this._obsList().find((q) => String(q.id) === String(d.id)); if (!o) this._pop = null;
      else { const z = this._zoneAt({ x: o.cx, y: o.cy }); h3 = t.obstacle; sub = t.obs_met;
        if (o.type != null) rows.push([t.obs_type, fill(t.obs_kind, { n: o.type })]);
        rows.push([t.obs_size, `${this.n(Math.max(1, o.w / 10))} × ${this.n(Math.max(1, o.h / 10))} cm`]); if (z) rows.push([t.obs_where, z.name]); }
    } else if (d && d.kind === "zone") {
      const z = M && M.zones.find((q) => String(q.id) === String(d.id)); if (!z) this._pop = null;
      else { const st = this._zstat()[String(z.id)], pg = this._zprog(z.id), he = this._setEnt("height"), hs = he && this._hass.states[he];
        h3 = z.name; sub = st ? t["z_" + st] || nice(st) : t.z_idle;
        rows.push([t.area, `${this.n(z.area)} m²`]); if (pg != null) rows.push([t.progress, `${pg} %`]);
        rows.push([t.last_mowed, this._lastMowed(z.id) || t.never]);
        if (hs && !BAD.has(hs.state)) rows.push([t.height, `${this.n(+hs.state, 1)} ${(hs.attributes || {}).unit_of_measurement || ""}`.trim()]);
        extra = (pg != null ? `<div class="pbar"><i style="width:${pg}%"></i></div>` : "") + (this.feat & F_START ? `<button class="lg tint go" data-act="zmow" data-z="${esc(z.id)}" data-pk="start"${this._canStart(ph) ? "" : " disabled"}>${svg("play", 20, "width:15px;height:15px")}<span>${esc(t.mow_this)}</span></button>` : ""); }
    }
    if (!this._pop) { pop.classList.remove("on"); pop.innerHTML = ""; delete pop.dataset.h; return; }
    const html = `<button class="x" data-act="popx" aria-label="${esc(t.close)}">${svg("close")}</button><h3>${esc(h3)}</h3>${sub ? `<div class="sub2">${esc(sub)}</div>` : ""}<div class="kv">${rows.map(([k, v]) => `<span>${esc(k)}</span><b>${esc(v)}</b>`).join("")}</div>${extra}`;
    if (pop.dataset.h !== html) { pop.dataset.h = html; pop.innerHTML = html; pop.setAttribute("aria-label", h3); }
    pop.classList.add("on");
    const top = this.$(".gtop"), y = (top.offsetHeight ? top.offsetTop + top.offsetHeight : 0) + 10;
    Object.assign(pop.style, this._phone ? { left: "4px", right: "4px", top: y + "px" } : { right: "12px", left: "auto", top: y + "px" });
  }
  // alerts first, then the conditions: weather, Wi-Fi, rain pause, quiet hours, the next run
  _conditions(ph) {
    const t = this.t, H = (this._hass && this._hass.states) || {}, p = this._cfg.entity_prefix || "dreame_a1_pro";
    const al = ALERTS.filter(([k]) => this.sv(k) === "on").map(([, s, c]) => `<div class="al ${c}">${svg("alert")}<span>${esc(t[s])}</span></div>`).join("");
    const chips = [], hhmm = (v) => { const d = typeof v === "number" ? new Date(v < 1e12 ? v * 1000 : v) : new Date(v); return isNaN(d) ? null : [d, d.toLocaleTimeString(this.lang, { hour: "2-digit", minute: "2-digit" })]; };
    const w = this.st("weather");
    if (w && !BAD.has(w.state)) { const k = WX[w.state] || "odd", tp = w.attributes ? +w.attributes.temperature : NaN;
      const ic = k === "sunny" ? "sun" : k === "clear" ? "moon" : ["rainy", "pouring", "storm", "sleet", "hail"].includes(k) ? "drop" : k === "snowy" ? "snow" : "cloud";
      chips.push(`<div class="chip ${["sunny", "partly"].includes(k) ? "warm" : "cool"}">${svg(ic)}${Number.isFinite(tp) ? `<b>${esc(this.n(tp))}°</b>` : ""}<span>${esc(t["w_" + k])}</span></div>`); }
    const rain = H[`binary_sensor.${p}_rain_protection`] || H[this._setEnt("rain") || ""], hu = rain && rain.attributes && rain.attributes.hold_until && hhmm(rain.attributes.hold_until);
    if (hu && hu[0] > new Date()) chips.push(`<div class="chip cool">${svg("drop")}<span>${esc(fill(t.rain_hold, { t: hu[1] }))}</span></div>`);
    const dnd = H[this._setEnt("dnd") || ""], A = dnd && dnd.attributes;
    if (dnd && dnd.state === "on" && A && /^\d\d:\d\d$/.test(A.start) && /^\d\d:\d\d$/.test(A.end)) { const now = new Date(), m = now.getHours() * 60 + now.getMinutes(), a = +A.start.slice(0, 2) * 60 + +A.start.slice(3), b = +A.end.slice(0, 2) * 60 + +A.end.slice(3);
      chips.unshift(`<div class="chip${a < b ? m >= a && m < b : m >= a || m < b ? " now" : ""}">${svg("moon")}<span>${esc(A.start)}–${esc(A.end)}</span></div>`); }
    const html = [al, this._phone ? "" : chips.slice(0, 3).join("")], ae = this.$(".halerts"), ce = this.$(".gtop .chips"); // alerts on the mower; weather and quiet hours on the map (a phone's map is small: they stay off it)
    if (ae.dataset.h !== html[0]) { ae.dataset.h = html[0]; ae.innerHTML = html[0]; ae.setAttribute("aria-label", t.alerts); }
    if (ce.dataset.h !== html[1]) { ce.dataset.h = html[1]; ce.innerHTML = html[1]; }
  }
  _img(n) { return this._ci && n in this._ci ? this._ci[n] : IMG[n] || null; }
  _rainHold() { const re = this._setEnt("rain"), s = re && this._hass && this._hass.states[re], hu = s && s.attributes && s.attributes.hold_until, d = hu && new Date(typeof hu === "number" ? (hu < 1e12 ? hu * 1000 : hu) : hu);
    return this.sv("rain_hold") === "on" || !!(d && !isNaN(d) && d > new Date()); }
  // ---------- at a glance ----------
  _hm(d) { return d.toLocaleTimeString(this.lang, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" }); }
  // the weather entity's hourly forecast (weather/subscribe_forecast); false when it has none
  _fcSub() {
    const h = this._hass, conn = h && h.connection, id = this._e && this._e.weather, key = conn && h.states && h.states[id] ? id : null;
    if (conn === this._fcConn && key === this._fcId) return;
    this._fcStop(); this._fcConn = conn; this._fcId = key; this._fc = null;
    if (!key || !this.isConnected) return;
    if (typeof conn.subscribeMessage !== "function") { this._fc = false; return; }
    const tok = this._fcTok = {};
    try {
      conn.subscribeMessage((m) => { if (this._fcTok !== tok) return; this._fc = m && Array.isArray(m.forecast) && m.forecast.length ? m.forecast : false; this._update(); }, { type: "weather/subscribe_forecast", forecast_type: "hourly", entity_id: key })
        .then((un) => { if (this._fcTok === tok) this._fcUn = un; else if (typeof un === "function") un(); }, () => { if (this._fcTok === tok) { this._fc = false; this._update(); } });
    } catch (e) { this._fc = false; }
  }
  _fcStop() { this._fcTok = null; const u = this._fcUn; this._fcUn = null; this._fcConn = this._fcId = undefined; if (typeof u === "function") { try { const r = u(); if (r && r.catch) r.catch(() => {}); } catch (e) { /* already closed */ } } }
  // the verdict and its chips: ground (rain sensor, rain pause), temperature (frost protection), the hourly forecast
  _readyData() {
    const t = this.t, H = (this._hass && this._hass.states) || {}, w = this.st("weather"), now = new Date(), chips = [];
    const re = this._setEnt("rain"), rs = re && H[re], hold = this._rainHold(), hu = rs && rs.attributes && rs.attributes.hold_until, hd = hu && new Date(typeof hu === "number" ? (hu < 1e12 ? hu * 1000 : hu) : hu);
    const rainOff = rs && rs.state === "off";
    chips.push({ k: "ground", icon: "drop", tone: hold ? "info" : rainOff ? "dim" : "ok", lb: hold ? t.rd_wet : t.rd_dry,
      d: hold ? (hd && !isNaN(hd) && hd > now ? fill(t.rain_hold, { t: this._hm(hd) }) : t.rd_g_wet) : rainOff ? t.rd_g_off : t.rd_g_dry });
    const tp = w && w.attributes ? parseFloat(w.attributes.temperature) : NaN, fe = this._setEnt("frost"), frost = !!(fe && H[fe] && H[fe].state === "on");
    const cold = frost && Number.isFinite(tp) && tp < FROST_C;
    if (w && !BAD.has(w.state)) chips.push({ k: "temp", icon: cold ? "snow" : "sun", tone: cold ? "cold" : "ok", lb: Number.isFinite(tp) ? `${this.n(tp)} ${(w.attributes || {}).temperature_unit || "°C"}` : "–",
      d: !Number.isFinite(tp) ? t.rd_t_none : frost ? fill(t.rd_t_frost, { n: FROST_C }) : t.rd_frost_off });
    const fc = Array.isArray(this._fc) ? this._fc.map((e) => ({ ...e, at: new Date(e.datetime) })).filter((e) => !isNaN(e.at) && e.at > now - 3600e3).sort((a, b) => a.at - b.at) : null;
    const wet = fc && fc.find(wetHour), span = fc && fc.length ? Math.round((fc[fc.length - 1].at - now) / 3600e3) : 0;
    if (w && !BAD.has(w.state)) chips.push(fc && fc.length ? (wet ? { k: "fc", icon: "drop", tone: "warn", lb: fill(t.rd_f_rain, { t: this._hm(wet.at) }), d: fill(t.rd_fd_rain, { t: this._hm(wet.at), p: Number.isFinite(+wet.precipitation_probability) ? Math.round(+wet.precipitation_probability) : "–" }) }
      : { k: "fc", icon: "cloud", tone: "ok", lb: fill(t.rd_f_dry, { n: span }), d: fill(t.rd_fd_dry, { n: span }) }) : { k: "fc", icon: "cloud", tone: "dim", lb: t.rd_f_none, d: this._fc === null ? "…" : t.rd_fd_none });
    const raining = hold || (w && WET.has(w.state));
    let v, tone, icon;
    if (raining) [v, tone, icon] = [t.rd_raining, "info", "drop"];
    else if (cold) [v, tone, icon] = [t.rd_cold, "cold", "snow"];
    else if (wet && wet.at - now < 2 * 3600e3) [v, tone, icon] = [fill(t.rd_rain_at, { t: this._hm(wet.at) }), "warn", "drop"]; // less than about one run of dry weather
    else { // dry: until the rain, or until quiet hours start, whichever comes first
      const dn = H[this._setEnt("dnd") || ""], A = dn && dn.attributes, ends = wet ? [wet.at] : [];
      if (dn && dn.state === "on" && A && /^\d\d:\d\d$/.test(A.start)) { const q = new Date(now); q.setHours(+A.start.slice(0, 2), +A.start.slice(3), 0, 0); if (q > now) ends.push(q); }
      const until = ends.sort((a, b) => a - b)[0];
      [v, tone, icon] = [until ? fill(t.rd_ok_until, { t: this._hm(until) }) : t.rd_ok, "ok", "leaf"];
    }
    return { v, tone, icon, chips };
  }
  _ready(ph) {
    this._fcSub();
    const t = this.t, R = this._readyData(), on = this.online, ch = (k) => R.chips.find((c) => c.k === k), phone = this._phone;
    const keys = phone ? R.chips.map((c) => c.k) : ["ground", "wx"]; if (this._rk && !keys.includes(this._rk)) this._rk = null;
    // a phone: the verdict and its three chips at the top of the Schedule tab; a tablet: the verdict on a chip in the bar (with the temperature and the forecast)
    const el = this.$(".ready"), html = phone ? `<div class="ctitle t"><b>${esc(t.rd_title)}</b></div><div class="rv t t-${R.tone}" role="status">${svg(R.icon)}<span>${esc(R.v)}</span></div>`
      + `<div class="rcs">${R.chips.map((c) => `<button class="lg hc rc t-${c.tone}" data-act="rchip" data-k="${c.k}" aria-expanded="${this._rk === c.k}" aria-label="${esc(c.lb + ": " + c.d)}"${on ? "" : " disabled"}>${svg(c.icon)}<span>${esc(c.lb)}</span></button>`).join("")}</div>` : "";
    el.setAttribute("aria-label", t.rd_title);
    if (el.dataset.h !== html) { el.dataset.h = html; el.innerHTML = html; }
    const tp = ch("temp"), fc = ch("fc"), sub = [tp && tp.lb, fc && fc.lb].filter(Boolean).join(" · ");
    const wx = phone ? "" : `<button class="lg wxb t-${R.tone}" data-act="rchip" data-k="wx" aria-expanded="${this._rk === "wx"}" aria-label="${esc([R.v, sub].filter(Boolean).join(". "))}"${on ? "" : " disabled"}><span class="ic">${svg(R.icon)}</span><span class="tx"><b>${esc(R.v)}</b>${sub ? `<i>${esc(sub)}</i>` : ""}</span></button>`, we = this.$(".wx");
    if (we.dataset.h !== wx) { we.dataset.h = wx; we.innerHTML = wx; }
    const dk = this.$(".dock"); dk.classList.remove("tight"); if (!phone && dk.offsetHeight > 120) dk.classList.add("tight"); // a bar that wraps: the verdict chip keeps its icon, the main button narrows
    const vs = dk.querySelector(".vsep"); vs.style.visibility = dk.querySelector(".hgt").offsetTop > vs.offsetTop + 8 ? "hidden" : ""; // no separator left dangling at the end of a wrapped first row
    // the open chip's detail, next to it
    const host = this.$(".rbubh"), open = this._rk === "wx" ? { lb: R.v, d: [tp && tp.d, fc && fc.d].filter(Boolean).join(" ") } : this._rk && ch(this._rk);
    const bh = open ? `<div class="lg panel rbub" role="status"><b>${esc(open.lb)}</b>${esc(open.d)}</div>` : "";
    if (host.dataset.h !== bh) { host.dataset.h = bh; host.innerHTML = bh; }
    const bub = host.firstElementChild, btn = open && this.$(this._rk === "wx" ? ".wxb" : this._rk === "ground" && !phone ? ".lcol .rc" : `.ready .rc[data-k="${this._rk}"]`);
    if (bub && btn) { const f = this.$(".first").getBoundingClientRect(), r = btn.getBoundingClientRect(), up = r.bottom + 8 + bub.offsetHeight > f.bottom - 8;
      bub.style.left = Math.max(8, Math.min(f.width - bub.offsetWidth - 8, r.left - f.left)) + "px"; bub.style.top = (up ? r.top - f.top - 8 - bub.offsetHeight : r.bottom - f.top + 6) + "px"; }
    this._phoneVerdict = R;
  }
  _sortedRuns() { return this._runs().slice().sort((a, b) => (typeof a.start === "number" && typeof b.start === "number" ? b.start - a.start : String(b.start).localeCompare(String(a.start)))); }
  // this week, Monday first: [{date, area, runs}] from the work log
  _week() { // the last seven days, today last: [{k, d, runs, area, now}] from the work log
    const now = new Date(), runs = this._runs();
    return [6, 5, 4, 3, 2, 1, 0].map((back) => { const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - back), rs = runs.filter((r) => { const q = new Date(r.start); return !isNaN(q) && q.toDateString() === d.toDateString(); });
      return { k: DAYS[(d.getDay() + 6) % 7], d, runs: rs, area: rs.reduce((s, r) => s + (Number.isFinite(+r.area_m2) && r.area_m2 !== null ? +r.area_m2 : 0), 0), min: rs.reduce((s, r) => s + (Number.isFinite(+r.minutes) && r.minutes !== null ? +r.minutes : 0), 0), now: !back }; });
  }
  _glance(ph) {
    const t = this.t, el = this.$(".glance"), on = this.online, last = this._sortedRuns()[0], nx = this._nextRun(), ld = last && new Date(last.start);
    const inPane = true, wk = this._week(), max = Math.max(1, ...wk.map((d) => d.area), this._M ? this._M.area : 0);
    const lastTxt = ld && !isNaN(ld) ? ld.toLocaleString(this.lang, { weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }) : t.no_runs;
    const lastSub = last ? [Number.isFinite(+last.area_m2) && last.area_m2 !== null && `${this.n(+last.area_m2)} m²`, Number.isFinite(+last.minutes) && last.minutes !== null && fill(t.minutes, { n: Math.round(last.minutes) })].filter(Boolean).join(" · ") : "";
    const nxTxt = nx ? `${t["d_" + nx[0]]} ${nx[1]}` : t.no_plan, nxSub = nx && nx[2] ? nx[2] : "";
    const lr = `<span><small>${esc(t.lr_last)}</small><b>${esc(lastTxt)}</b>${lastSub && inPane ? `<i>${esc(lastSub)}</i>` : ""}</span><span><small>${esc(t.lr_next)}</small><b>${esc(nxTxt)}</b>${nxSub && inPane ? `<i>${esc(nxSub)}</i>` : ""}</span>`; // the column is narrow: the details stay in the label
    const any = wk.some((d) => d.runs.length), dl = (d) => d.d.toLocaleDateString(this.lang, { weekday: "long", day: "numeric", month: "long" });
    const bars = any ? `<div class="wk" role="group" aria-label="${esc(t.wk_title)}">${wk.map((d, i) => `<button class="wd${d.runs.length ? " run" : ""}${d.now ? " now" : ""}${this._wsel === i ? " on" : ""}" data-act="wday" data-d="${i}" style="--h:${(4 + 96 * d.area / max).toFixed(1)}px" aria-label="${esc(d.runs.length ? fill(t.wk_day, { d: dl(d), a: this.n(d.area) }) : fill(t.wk_none, { d: dl(d) }))}"${d.runs.length && on ? "" : " disabled"}><i></i><span>${esc(t["d_" + d.k])}</span></button>`).join("")}</div>` : "";
    const note = !any ? t.wk_empty : this._wnote || "";
    const runs = wk.reduce((a, d) => a + d.runs.length, 0), area = wk.reduce((a, d) => a + d.area, 0), mins = wk.reduce((a, d) => a + d.min, 0);
    const tot = runs ? `<div class="htot"><span><b>${esc(runs === 1 ? t.run_1 : fill(t.runs_n, { n: runs }))}</b></span>${area ? `<span><b>${esc(this.n(area))} m²</b><small>${esc(t.tot_area)}</small></span>` : ""}${mins ? `<span><b>${esc(fill(t.hm, { h: Math.floor(mins / 60), m: String(Math.round(mins % 60)).padStart(2, "0") }))}</b><small>${esc(t.tot_time)}</small></span>` : ""}</div>` : "";
    const html = `<div class="sec"><b class="t">${esc(t.wk7_title)}</b></div>${tot}${bars}${note ? `<div class="wnote" role="status">${esc(note)}</div>` : ""}<div class="lr">${lr}</div>`;
    el.setAttribute("aria-label", t.wk7_title);
    if (el.dataset.h !== html) { el.dataset.h = html; el.innerHTML = html; }
  }
  _edgeList() { const e = this._G && this._G.edges; return Array.isArray(e) ? e.filter((q) => Array.isArray(q) && q.length === 2 && q.every((v) => Number.isInteger(+v))).map((q) => [+q[0], +q[1]]) : []; }
  _spotList() { const e = this._G && this._G.spots; return Array.isArray(e) ? e.map((q) => (q && typeof q === "object" ? q.id : q)).filter((v) => Number.isInteger(+v) && v !== null).map(Number) : []; }
  // quick mow: a wheel of zone cards (flick, drag, mouse wheel or arrow keys; the centred card is the one), Zones / Edges / Spot, one action
  _zItems() {
    const M = this._M; if (!M) return [];
    if (this._zm === "spots") { const sp = (this._G && this._G.spots) || []; return this._spotList().map((id) => { const o = sp.find((q) => q && q.id === id); return { id, name: (o && o.name) || `${this.t.r_spot} ${id}`, spot: true }; }); }
    const ed = this._zm === "edges" ? new Set(this._edgeList().map((q) => q[0])) : null;
    return [...(ed ? [] : [{ id: "all", all: true, name: this.t.all_zones, area: M.area }]), ...M.zones.filter((z) => !ed || ed.has(z.id))]; // zones: the whole garden first, as its own tile
  }
  _zFocusZone() { // the focused zone, when the picker is on screen
    const tr = this.$(".quick .zp"); if (!tr || !tr.offsetWidth || this._zm === "spots") return null;
    const it = this._zItems()[this._zi || 0]; return it && !it.spot && !it.all ? it : null;
  }
  _zThumbs() { // each zone as on the map: drawn on its own small canvas, a quarter turn when it is taller than wide (as the map turns a tall garden), kept until the model, the light or the textures change
    const M = this._M, tod = this._tod(), key = [M && M.zones.length, M && M.W, M && M.H, tod, Object.keys(IMG).length].join();
    if (this._thK === key) return this._th; this._thK = key; this._th = {}; this._thA = {};
    if (!M) return this._th;
    const TW = 224, TH = 116;
    for (const z of [{ id: "all", poly: [[M.minX, M.minY], [M.maxX, M.maxY]] }, ...M.zones]) try { // "all": the whole garden, for the All zones tile
      const xs = z.poly.map((q) => q[0]), ys = z.poly.map((q) => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, bw = (x1 - x0) * 1.16 || 1, bh = (y1 - y0) * 1.16 || 1, rot = bh > bw * 1.12;
      const s = rot ? Math.min(TW / bh, TH / bw) : Math.min(TW / bw, TH / bh); // the whole zone in the tile; the land around fills the rest
      const A = rot ? [0, -s, -s, 0, TW / 2 + s * cy, TH / 2 + s * cx] : [s, 0, 0, -s, TW / 2 - s * cx, TH / 2 + s * cy];
      const o = document.createElement("canvas"); o.width = TW; o.height = TH;
      drawGarden(o, M, A, true, 1, false, tod, Math.max(1, 16 / (640 * s))); // dock as big next to the lawn as on the map
      this._thA[z.id] = A; this._th[z.id] = o.toDataURL("image/jpeg", .82);
    } catch (e) { console.warn("mower-glass-card: zone pictures", e); }
    return this._th;
  }
  _quick(ph) {
    const t = this.t, el = this.$(".quick"), M = this._M, on = this.online;
    if (!M || !M.zones.length) { if (el.innerHTML) { el.innerHTML = ""; delete el.dataset.h; delete el.dataset.r; } return; }
    if (!el.querySelector(".zp")) el.innerHTML = `<div class="ctitle t"><b></b></div><div class="zwrap"><div class="zp" role="listbox" aria-orientation="horizontal"></div></div><div class="zrow"></div><div class="zq"></div>`;
    if (this._zm === "edges" && !this._edgeList().length || this._zm === "spots" && !this._spotList().length) this._zm = "zones";
    const mode = this._zm || "zones", items = this._zItems(); this._zi = Math.max(0, Math.min(items.length - 1, this._zi ?? (items[0] && items[0].all && items.length > 1 ? 1 : 0))); // the first zone is picked, not All zones
    const f = this.feat, why = !(f & F_START) ? (f & (F_PAUSE | F_DOCK) ? t.cmd_part : t.cmd_off) : null, go = this._canStart(ph), bot = this._img("mower-v2"), pos = this._pos(), zin = on && this._zoneAt(pos);
    el.setAttribute("aria-label", t.q_title); el.querySelector(".ctitle b").textContent = t.q_title;
    const tr = el.querySelector(".zp"); tr.setAttribute("aria-label", `${t.q_title}. ${t.zp_hint}`);
    const cards = items.map((z, i) => {
      let sv, sub = "", pg = null;
      if (z.spot) sv = `<svg viewBox="0 0 100 60" aria-hidden="true"><circle class="zs2" cx="50" cy="30" r="24"/><circle class="zs1" cx="50" cy="30" r="13"/><circle cx="50" cy="30" r="4" fill="#fff"/></svg>`;
      else if (z.all) { const th = this._zThumbs().all; sv = th ? `<img class="zth" alt="" src="${th}">` : ""; }
      else { const th = this._zThumbs()[z.id]; pg = this._zprog(z.id); sub = pg != null ? `${pg} %` : this._lastMowed(z.id, true) || t.zp_sub_never;
        const A = this._thA && this._thA[z.id], here = bot && A && zin && zin.id === z.id; // the mower only on the zone it is in, at map scale
        const P = (x, y) => [A[0] * x + A[2] * y + A[4], A[1] * x + A[3] * y + A[5]], m = here && P(pos.x, pos.y), hd = here && P(pos.x + Math.cos(pos.a * Math.PI / 180) * 100, pos.y + Math.sin(pos.a * Math.PI / 180) * 100);
        const ms = here ? `left:${(m[0] / 2.24).toFixed(1)}%;top:${(m[1] / 1.16).toFixed(1)}%;height:${(640 * Math.hypot(A[0], A[1]) / 1.16).toFixed(1)}%;transform:translate(-50%,-50%) rotate(${(Math.atan2(hd[1] - m[1], hd[0] - m[0]) * 180 / Math.PI + 90).toFixed(0)}deg)` : "";
        sv = `${th ? `<img class="zth${mode === "edges" ? " ze" : ""}" alt="" src="${th}">` : ""}${here ? `<img class="zbot" alt="" src="${esc(bot.src)}" style="${ms}">` : ""}`; }
      const area = z.spot ? "" : `${this.n(z.area)} m²`, lab = [z.name, area, sub].filter(Boolean).join(", ");
      return `<button class="lg zc${z.all ? " zall" : ""}" role="option" data-act="zpick" data-i="${i}" aria-label="${esc(lab)}"${on ? "" : " disabled"}><span class="zsv">${sv}</span><b>${esc(z.name)}</b><small>${esc([area, sub].filter(Boolean).join(" · "))}</small>${pg != null ? `<i class="zpg"><i style="width:${pg}%"></i></i>` : ""}</button>`;
    }).join("");
    const k = [mode, cards].join("|");
    if (el.dataset.h !== k) { el.dataset.h = k; tr.innerHTML = cards; tr.style.setProperty("--zn", Math.max(4, Math.min(5, items.length))); }
    tr.classList.toggle("scroll", !this._phone && tr.parentNode.clientWidth / Math.min(5, items.length) < 100); // a narrow panel: one row that scrolls, as on a phone // All zones + four zones still one row
    const cur = items[this._zi], off = !!why, lb = !cur ? "" : cur.all ? t.q_mow_all : mode === "edges" ? fill(t.q_mow_edge, { z: cur.name }) : fill(t.q_mow, { z: cur.name });
    const segs = [["zones", t.zm_zones, ""], ["edges", t.zm_edges, this._edgeList().length ? "" : " off"], ["spots", t.zm_spots, this._spotList().length ? "" : " off"]]
      .map(([m, l, o]) => `<button class="${m === mode ? "on" : ""}${o}" role="radio" aria-checked="${m === mode}" data-act="zmode" data-m="${m}"${on ? "" : " disabled"}>${esc(l)}</button>`).join("");
    const row = `<div class="lg seg zseg" role="radiogroup" aria-label="${esc(t.q_title)}"><span class="lg lens"></span>${segs}</div>`
      + `<button class="lg ${off ? "" : "tint "}zgo${off ? " off" : ""}" data-act="qmow" data-q="${cur && cur.all ? "all" : mode === "zones" ? "zone" : mode}" data-v="${cur ? cur.id : ""}"${off ? ' aria-disabled="true"' : ' data-pk="start"'}${on && cur && (off || go) ? "" : " disabled"}>${svg(off ? "lock" : mode === "edges" ? "edge" : "play", 20, "width:16px;height:16px;flex:none")}<span>${esc(lb)}</span></button>`;
    const zr = el.querySelector(".zrow"); if (el.dataset.r !== row) { el.dataset.r = row; zr.innerHTML = row; this._seat(); }
    const qn = this._qn ? `<div class="lg panel qnote" role="status">${svg("lock", 20, "width:14px;height:14px;vertical-align:-2px;margin-right:6px")}${esc(this._qn)}</div>` : "", zq = el.querySelector(".zq");
    if (zq.innerHTML !== qn) zq.innerHTML = qn;
    this._zFx();
  }
  _zGo(i) { // pick card i (a tap, the arrow keys, a zone tapped on the map)
    const tr = this.$(".zp"); if (!tr) return; const n = tr.children.length; if (!n) return;
    this._zi = Math.max(0, Math.min(n - 1, i)); this._update();
  }
  _zSpin(id) { // a zone tapped on the map: the wheel turns to it
    if (this._zm === "spots" || (this._zm === "edges" && !this._edgeList().some((q) => q[0] === id))) { this._zm = "zones"; this._update(); }
    const i = this._zItems().findIndex((z) => z.id === id); if (i >= 0) this._zGo(i);
  }
  _zFx() { // the picked card: highlighted, the one in the tab order; a phone's row scrolls it into view
    const tr = this.$(".zp"); if (!tr) return; const cs = [...tr.children];
    cs.forEach((e, j) => { e.classList.toggle("on", j === this._zi); e.setAttribute("aria-selected", j === this._zi); e.tabIndex = j === this._zi ? 0 : -1; });
    const c = cs[this._zi]; if (c && tr.scrollWidth > tr.clientWidth && (c.offsetLeft < tr.scrollLeft || c.offsetLeft + c.offsetWidth > tr.scrollLeft + tr.clientWidth)) tr.scrollLeft = c.offsetLeft;
  }
  _zpWire() {
    const qk = this.$(".quick"), tr = () => qk.querySelector(".zp");
    qk.addEventListener("keydown", (e) => { const z = tr(); if (!z || !z.contains(e.target)) return;
      const k = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -1, ArrowDown: 1 }[e.key], n = z.children.length;
      const i = k ? this._zi + k : e.key === "Home" ? 0 : e.key === "End" ? n - 1 : null; if (i == null) return;
      e.preventDefault(); this._zGo(i); const c = z.children[Math.max(0, Math.min(n - 1, i))]; if (c) c.focus({ preventScroll: true }); });
  }
  // the mower on its station (or the empty station while it mows), with its state written on the hardware
  _hero(ph) {
    const t = this.t, on = this.online, stg = this.$(".stage"), wrap = this.$(".hwrap"), tod = this._tod(), phone = this._phone, w = stg.clientWidth, h = stg.clientHeight;
    stg.setAttribute("aria-label", t.hero); stg.dataset.style = "glow"; stg.classList.toggle("pins", !!this._pins);
    const pin = this.$(".hpin"); pin.setAttribute("aria-pressed", String(!!this._pins)); pin.setAttribute("aria-label", t.pins);
    stg.classList.toggle("night", tod === "night"); stg.classList.toggle("off", !on);
    stg.classList.toggle("chg", ph === "charging"); stg.classList.toggle("live", ph === "mowing" || ph === "returning");
    stg.classList.toggle("under", !phone && this._tab === "care" && !!this._img("underside")); // Care on a tablet: the underside takes the mower's place
    if (!w || !h) return;
    const I = this._heroItems(ph), R = this._ringData(ph, I), tone = R.tone; stg.dataset.tone = tone;
    // the ring fills the stage; the mower stands on its lower half and runs out under it; the figure sits in its upper half
    const ah = this._duo || this._cover ? this.$(".halerts").offsetHeight : 0, pad = ah && ah + 12; // the alerts stand above the ring, not on its figure
    const hr = this._cover ? 2.42 : 2.62, r = Math.max(pad ? 24 : 36, Math.min(w / 2 - 8, (h - pad - 8) / hr)), cx = w / 2, cy = pad + (h - pad - hr * r) / 2 + r + 4, hs = Math.max(.3, Math.min(1.15, r / 210));
    stg.style.setProperty("--hs", hs.toFixed(3));
    const hi = this._img("hero"), ar = hi ? hi.naturalWidth / hi.naturalHeight : 860 / 720;
    let fh = (this._duo || this._cover ? 1.5 : 1.3) * r, fw = fh * ar; const mw = Math.min(w - 8, (this._duo || this._cover ? 2.8 : 2.4) * r); if (fw > mw) { fw = mw; fh = fw / ar; }
    const wl = cx - fw / 2, wt = cy + 1.3 * r - fh;
    Object.assign(wrap.style, { width: fw + "px", height: fh + "px", left: wl + "px", top: wt + "px" });
    const f = (v) => v.toFixed(1), ring = this.$(".ring");
    ring.setAttribute("width", w); ring.setAttribute("height", h); ring.setAttribute("class", `ring t-${tone}`);
    ring.innerHTML = `<circle class="tk" cx="${f(cx)}" cy="${f(cy)}" r="${f(r)}"/>${R.v > 0 ? `<circle class="ar" cx="${f(cx)}" cy="${f(cy)}" r="${f(r)}" pathLength="100" stroke-dasharray="${f(R.v)} 100" transform="rotate(-90 ${f(cx)} ${f(cy)})"/>` : ""}`;
    const big = this.$(".big"); big.style.left = f(cx) + "px"; big.style.top = f(cy - .78 * r) + "px"; big.classList.toggle("none", R.n == null);
    big.querySelector("b").innerHTML = R.n == null ? "" : `${esc(R.n)}<u>%</u>`; big.querySelector("span").textContent = R.cap;
    big.setAttribute("aria-label", [R.n != null && `${R.n} %`, R.cap].filter(Boolean).join(", "));
    const [gx, gy, grx, gry] = (this._cfg.hero_ground || HERO_GROUND).map((v, i) => +v / 100 * (i % 2 ? fh : fw)), gs = this.$(".hground");
    gs.setAttribute("width", f(fw)); gs.setAttribute("height", f(fh)); gs.setAttribute("class", `hground t-${tone}`); gs.innerHTML = `<ellipse cx="${f(gx)}" cy="${f(gy)}" rx="${f(grx)}" ry="${f(gry)}"/>`;
    const im = this.$(".hm"); im.style.visibility = hi ? "" : "hidden"; if (hi && im.getAttribute("src") !== hi.src) im.src = hi.src;
    const bx = { l: im.offsetLeft, t: im.offsetTop, w: im.offsetWidth, h: im.offsetHeight }, parts = { ...HERO_PARTS, ...(this._cfg.hero_parts || {}) };
    const key = JSON.stringify([I, fw, fh, w, h, bx, this.lang, this._hpop, phone, tone]);
    if (key !== this._heroKey) {
      this._heroKey = key;
      this.$(".hls").innerHTML = "";
      this._glow(I, { fw, fh, w, h, wl, wt, bx, parts, phone, tone, box: { l: -wl, r: w - wl, t: -wt, b: h - wt } });
    }
    this._heroTail(ph);
  }
  // the ring: the task while one runs (an estimate marked ≈), else the battery; red on an error, empty offline
  _ringData(ph, I) {
    const t = this.t;
    if (!this.online) return { v: 0, tone: "dim", n: null, cap: t.s_offline };
    if (ph === "error") return { v: 100, tone: "err", n: null, cap: "" };
    if (["mowing", "paused", "returning"].includes(ph)) {
      const pg = this._prog(); if (pg == null) return { v: 0, tone: "ok", n: null, cap: "" };
      const back = ph === "mowing" && this.ok("remaining_time") ? new Date(Date.now() + this.num("remaining_time") * 60e3) : null;
      return { v: pg, tone: "ok", n: `${this._progEst ? "≈ " : ""}${Math.round(pg)}`, cap: [t.ring_mowed, back && fill(t.ring_back, { t: this._hm(back) })].filter(Boolean).join(" · ") };
    }
    const b = I.find((q) => q.k === "bat"); if (!b) return { v: 0, tone: "dim", n: null, cap: "" };
    const nx = this._nextRun();
    return { v: b.num, tone: b.tone, n: String(Math.round(b.num)), cap: [b.note || t.battery, nx && !this._duo && fill(t.next_run, { d: t["d_" + nx[0]], t: nx[1] })].filter(Boolean).join(" · ") };
  }
  // the mower's status, one list for the three hero styles
  _heroItems(ph) {
    const t = this.t, on = this.online, H = (this._hass && this._hass.states) || {}, I = [];
    const sw = (k) => { const e = this._setEnt(k), q = e && H[e]; return q && !BAD.has(q.state) ? { v: q.state === "on", e: this._writable(e) ? e : null, txt: q.state === "on" ? t.on : q.state === "off" ? t.off : nice(q.state) } : null; };
    const pct = (k) => this.ok(k) ? Math.max(0, Math.min(100, this.num(k))) : null, life = (v) => v < 15 ? "warn" : "ok";
    const bat = on ? pct("battery") : null, cold = this.sv("a_cold") === "on", rh = this._rainHold();
    if (bat != null) { const ra = this._setEnt("recharge"), rb = this._setEnt("resume_at"), A = ra && H[ra], B = rb && H[rb];
      I.push({ k: "bat", lb: t.battery, val: `${Math.round(bat)} %`, num: bat, icon: cold ? "snow" : ph === "charging" ? "bolt" : "bat", note: cold ? t.cold_s : ph === "charging" ? t.s_charging : "",
        tone: cold ? "cold" : ph === "error" ? "err" : ph === "charging" ? "chg" : bat < 20 ? "warn" : "ok", more: A && B && !BAD.has(A.state) && !BAD.has(B.state) ? fill(t.recharge, { a: this.n(+A.state), b: this.n(+B.state) }) : "" }); }
    const bl = pct("blades_left"); if (bl != null) I.push({ k: "blades", lb: t.blades, val: `${Math.round(bl)} %`, num: bl, icon: "blade", tone: life(bl), more: fill(t.blades_n, { n: +this._cfg.blade_count || 3 }), left: fill(t.h_left, { n: this.n(bl / 100 * LIFE_H.blades_left) }), tab: "care" });
    const br = pct("cleaning_brush_left"); if (br != null) I.push({ k: "brush", lb: t.brush, sh: t.brush_s, val: `${Math.round(br)} %`, num: br, icon: "brush", tone: life(br), left: fill(t.h_left, { n: this.n(br / 100 * LIFE_H.cleaning_brush_left) }), tab: "care" });
    const dbm = +this.attr("task", "wifi_dbm"); if (on && Number.isFinite(dbm) && dbm < 0) I.push({ k: "wifi", lb: t.signal, val: `${dbm} dBm`, icon: "wifi", tone: dbm >= -70 ? "ok" : dbm >= -80 ? "warn" : "err", more: dbm >= -70 ? t.sig_good : dbm >= -80 ? t.sig_fair : t.sig_weak });
    const re = this._setEnt("rain"), rs = re && H[re], hu = rs && rs.attributes && rs.attributes.hold_until, hd = hu && new Date(typeof hu === "number" ? (hu < 1e12 ? hu * 1000 : hu) : hu), r = sw("rain");
    if (rh) I.push({ k: "rain", lb: t.rain_hold_s, val: hd && !isNaN(hd) ? fill(t.until, { t: hd.toLocaleTimeString(this.lang, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" }) }) : t.rain_holding, icon: "drop", tone: "info", note: "hold", e: r && r.e, on: !!(r && r.v), elb: t.rain_s, tab: "settings" });
    else if (r) I.push({ k: "rain", lb: t.rain_s, val: r.txt, icon: "drop", tone: r.v ? "info" : "dim", e: r.e, on: r.v, elb: t.rain_s, tab: "settings" });
    for (const [k, sk, lb, icon] of [["lidar", "obstacle", t.lidar, "lidar"], ["lift", "lift", t.lift_s, "lift"], ["child", "child", t.child_s, "lock"]]) {
      const q = sw(sk); if (q) I.push({ k, lb, sh: k === "lidar" ? "LiDAR" : "", val: q.txt, icon, tone: q.v ? (k === "lidar" ? "info" : "ok") : k === "lift" ? "warn" : "dim", e: q.e, on: q.v, elb: lb }); }
    if (!on) for (const q of I) q.tone = "dim"; // last known values, greyed: no light from a mower that cannot answer
    return I;
  }
  _hlab(q) { return `${q.lb}: ${q.val}${q.note && q.note !== "hold" ? " · " + q.note : ""}`; }
  _centroid(poly, bx) { const n = poly.length; return [bx.l + poly.reduce((s, q) => s + +q[0], 0) / n / 100 * bx.w, bx.t + poly.reduce((s, q) => s + +q[1], 0) / n / 100 * bx.h]; }
  // centred elements (data-px, data-py): kept in the box and pushed apart; while any still overlap, the least important goes
  _spread(E, box, drop) {
    const L = (e) => parseFloat(e.style.left), T = (e) => parseFloat(e.style.top);
    const cx = (e, v) => Math.max(box.l + e.offsetWidth / 2, Math.min(box.r - e.offsetWidth / 2, v)), cy = (e, v) => Math.max(box.t + e.offsetHeight / 2, Math.min(box.b - e.offsetHeight / 2, v));
    for (;;) {
      for (const e of E) { e.style.left = cx(e, +e.dataset.px) + "px"; e.style.top = cy(e, +e.dataset.py) + "px"; }
      for (let pass = 0; pass < 12; pass++) { let moved = false;
        for (let i = 0; i < E.length; i++) for (let j = i + 1; j < E.length; j++) { const a = E[i], c = E[j];
          const ox = (a.offsetWidth + c.offsetWidth) / 2 + 3 - Math.abs(L(a) - L(c)), oy = (a.offsetHeight + c.offsetHeight) / 2 + 3 - Math.abs(T(a) - T(c));
          if (ox <= 0 || oy <= 0) continue; moved = true;
          if (ox < oy) { const s = L(c) >= L(a) ? 1 : -1, ax = L(a), qx = L(c); a.style.left = cx(a, ax - s * (ox / 2 + .5)) + "px"; c.style.left = cx(c, qx + s * (ox / 2 + .5)) + "px"; }
          else { const s = T(c) >= T(a) ? 1 : -1, ay = T(a), qy = T(c); a.style.top = cy(a, ay - s * (oy / 2 + .5)) + "px"; c.style.top = cy(c, qy + s * (oy / 2 + .5)) + "px"; } }
        if (!moved) break; }
      const clash = E.some((a, i) => E.slice(i + 1).some((c) => (a.offsetWidth + c.offsetWidth) / 2 > Math.abs(L(a) - L(c)) + .5 && (a.offsetHeight + c.offsetHeight) / 2 > Math.abs(T(a) - T(c)) + .5));
      const k = clash && drop.find((d) => E.some((e) => e.dataset.k === d)); if (!k) return;
      const i = E.findIndex((e) => e.dataset.k === k); E[i].remove(); E.splice(i, 1);
    }
  }
  // the parts' markers: a small pill on each part (shown after a tap on the photo), a popover with the detail and its switch on tap; the photo itself stays clean (0.5.1: no light on it)
  _glow(I, g) {
    const hold = this._rainHold(), by = {};
    for (const q of I) { const p = PART_OF[q.k]; if (g.parts[p]) (by[p] = by[p] || []).push(q); }
    const H = [];
    for (const [p, Q] of Object.entries(by)) { const [x, y] = this._centroid(g.parts[p], g.bx);
      Q.forEach((q, i) => H.push(`<button class="hk hp t-${q.tone}${this._hpop === q.k ? " open" : ""}" data-act="hpop" data-k="${q.k}" aria-expanded="${this._hpop === q.k}" aria-label="${esc(this._hlab(q))}" data-px="${(x + (i - (Q.length - 1) / 2) * 48).toFixed(1)}" data-py="${y.toFixed(1)}"><span class="hpv">${svg(q.icon)}<b>${esc(q.val)}</b></span></button>`)); }
    const hl = this.$(".hls"); hl.innerHTML = H.join("");
    const E = [...hl.children]; this._spread(E, g.box, ["brush", "child", "wifi", "blades", ...(hold ? [] : ["rain"]), "lift", "lidar"]);
    this._hpopShow(I, E, hl, g);
  }
  // a part's detail next to its button: value, life left, notes, its switch, a link to the tab that has more
  _partAt(x, y) { // the part whose marker stands nearest to a tap on the photo
    const hl = this.$(".hwrap").getBoundingClientRect(); let k = null, d = Infinity;
    for (const e of this.$(".hls").querySelectorAll(".hp")) { const q = Math.hypot(hl.left + +e.dataset.px - x, hl.top + +e.dataset.py - y); if (q < d) { d = q; k = e.dataset.k; } }
    return k;
  }
  _hpopShow(I, E, hl, g) {
    const pe = E.find((e) => e.dataset.k === this._hpop && e.isConnected), q = pe && I.find((x) => x.k === this._hpop);
    if (!q) { if (this._hpop && !pe) this._hpop = null; return; }
    const t = this.t, tog = q.e ? `<button class="lg hc${q.on ? " on" : ""}${this._pend["set:" + q.e] ? " sending" : ""}" data-act="tog" data-e="${q.e}" role="switch" aria-checked="${q.on}"${this.online ? "" : " disabled"}>${svg(q.icon)}<span>${esc(q.elb)}</span><b>${esc(q.on ? t.on : t.off)}</b></button>` : "";
    hl.insertAdjacentHTML("beforeend", `<div class="lg panel hpop" role="dialog" aria-label="${esc(q.lb)}"><span class="ht">${esc(q.lb)}</span><b class="hv t-${q.tone}">${esc(q.val)}</b>${[q.note && q.note !== "hold" ? q.note : "", q.left, q.more].filter(Boolean).map((x) => `<small>${esc(x)}</small>`).join("")}${tog}${q.tab ? `<button class="lg hc hgo" data-act="gotab" data-tab="${q.tab}"${q.k === "blades" ? ' data-k="blades"' : ""}>${svg(q.tab === "care" ? "heart" : "gear", 24)}<span>${esc(q.tab === "care" ? t.go_care : t.go_set)}</span></button>` : ""}</div>`);
    const pop = hl.lastElementChild, pw = pop.offsetWidth, ph = pop.offsetHeight, px = parseFloat(pe.style.left), py = parseFloat(pe.style.top), B = g.box;
    const above = py - 24 - ph >= B.t + 4, top = above ? py - 24 - ph / 2 : Math.min(B.b - ph / 2 - 4, py + 24 + ph / 2);
    pop.style.left = Math.max(B.l + pw / 2 + 4, Math.min(B.r - pw / 2 - 4, px)) + "px"; pop.style.top = top + "px";
  }
  _heroTail(ph) {
    const t = this.t, H = (this._hass && this._hass.states) || {}, on = this.online, rh = this._rainHold();
    // chips under the mower: Find, mow despite the rain while its pause holds, the child lock
    const f = this.feat, M0 = this._M, chips = [], ce = this._setEnt("child"), cs = ce && H[ce];
    if ((f & F_START) && on) chips.push(`<button class="lg hc" data-act="find" data-pk="find">${svg("bell")}<span>${esc(t.find)}</span></button>`);
    if ((f & F_START) && rh) chips.push(`<button class="lg hc warm" data-act="rainmow" data-pk="start"${this._canStart(ph) ? "" : " disabled"}>${svg("drop")}<span>${esc(t.rain_go)}</span></button>`);
    if (this._duo && M0 && M0.zones.length === 1 && (f & F_START) && on) for (const [m, icon, l] of [["edges", "edge", this._edgeList()], ["spots", "play", this._spotList()]]) if (l.length) chips.push(`<button class="lg hc" data-act="solomow" data-m="${m}" data-pk="start"${this._canStart(ph) ? "" : " disabled"}>${svg(icon)}<span>${esc(t["zm_" + m])}</span></button>`);
    for (const [k, icon, lb] of [["lights", "sun", t.lights], ["child", "lock", t.child_s]]) { // the entity exists: a chip, its unknown state as "—"
      const e = this._setEnt(k), q = e && H[e]; if (!q) continue; const unk = BAD.has(q.state), v = q.state === "on", val = unk ? UNK : q.state === "on" ? t.on : q.state === "off" ? t.off : nice(q.state);
      chips.push(!unk && this._writable(e) && e.startsWith("switch.") ? `<button class="lg hc${v ? " on" : ""}${this._pend["set:" + e] ? " sending" : ""}" data-act="tog" data-e="${e}" data-k="${k}" role="switch" aria-checked="${v}"${on ? "" : " disabled"}>${svg(icon)}<span>${esc(lb)}</span><b>${esc(val)}</b></button>`
        : `<div class="lg hc ro" data-k="${k}" role="group" aria-label="${esc(lb + ": " + (unk ? t.unknown_l : val))}">${svg(icon)}<span>${esc(lb)}</span><b>${esc(val)}</b></div>`); }
    const hc = this.$(".hchips"), html = chips.join("");
    if (hc.dataset.h !== html) { hc.dataset.h = html; hc.innerHTML = html; hc.setAttribute("aria-label", t.actions); }
  }
  // the left column: battery, the task (or the garden), the blades; the rain sensor under them
  _lcol(ph) {
    const t = this.t, el = this.$(".lcol"), I = this._heroItems(ph), q = (k) => I.find((x) => x.k === k), M = this._M, run = ["mowing", "paused", "returning"].includes(ph), C = [];
    const card = (k, lab, v, sm, sub, bar, tone) => `<div class="lg panel scard t-${tone}" data-k="${k}" ${k === "blades" && this._care ? 'data-act="gopart" role="button" tabindex="0"' : 'role="group"'} aria-label="${esc([lab, v + (sm ? " " + sm : ""), sub].filter(Boolean).join(", "))}"><div class="k">${esc(lab)}</div><div class="v">${esc(v)}${sm ? `<small>${esc(sm)}</small>` : ""}</div>${sub ? `<div class="s">${esc(sub)}</div>` : ""}${bar != null ? `<i class="b2"><i style="width:${Math.max(0, Math.min(100, bar)).toFixed(1)}%"></i></i>` : ""}</div>`;
    const b = q("bat"), cs = this.sv("charging_state"), ch = cs === "charging" ? t.s_charging.toLowerCase() : cs === "charged" ? t.charged : ""; // as the mockup: the extra on the value's line
    if (b) C.push(card("bat", t.battery, String(Math.round(b.num)), ["%", b.note === t.cold_s ? b.note : !this._phone && ch].filter(Boolean).join(" · "), "", b.num, b.tone));
    const today = this._week().slice(-1)[0], ta = today && today.runs.length && today.area > 0 ? today.area : null;
    if (run && M) {
      const pg = this._prog(), ids = this._taskZones(), zs = M.zones.filter((z) => ids.includes(String(z.id))), area = zs.length ? zs.reduce((a, z) => a + z.area, 0) : M.area, ma = this.ok("mowed_area") ? this.num("mowed_area") : null;
      if (ma != null) C.push(card("mowed", t.c_mowed, this.n(ma), fill(t.c_of, { a: this.n(area) }), "", pg, "ok"));
      else if (pg != null) C.push(card("mowed", t.c_mowed, this._pctText(pg).replace(/ %$/, ""), "%", "", pg, "ok"));
    } else if (M && ta != null) C.push(card("mowed", t.c_today, this.n(ta), fill(t.c_of, { a: this.n(M.area) }), "", Math.min(100, ta / (M.area || 1) * 100), "ok"));
    else if (M) C.push(card("garden", t.garden, this.n(M.area), "m²", this._zn(M.zones.length), null, "ok"));
    const bl = q("blades"); if (bl) C.push(card("blades", t.blades, String(Math.round(bl.num)), `% · ${fill(t.h_short, { n: this.n(bl.num / 100 * LIFE_H.blades_left) })}`, "", bl.num, bl.tone === "warn" ? "err" : "warn"));
    const re = this._setEnt("rain"), R = !this._phone && re && this._hass && this._hass.states[re] ? this._readyData() : null, g = R && R.chips.find((c) => c.k === "ground");
    if (g) C.push(`<button class="lg hc rc rsen t-${g.tone}" data-act="rchip" data-k="ground" aria-expanded="${this._rk === "ground"}" aria-label="${esc(t.rain_s + ": " + g.lb + ". " + g.d)}"${this.online ? "" : " disabled"}><i class="dot"></i><span>${esc(t.rain_s)}</span><b>${esc(g.lb)}</b></button>`);
    el.classList.toggle("nobat", !!(this._duo || this._cover) && !run && ph !== "error" && !this.$(".stage").classList.contains("under")); // the ring already says the battery
    const html = C.join(""); el.setAttribute("aria-label", t.status);
    if (el.dataset.h !== html) { el.dataset.h = html; el.innerHTML = html; }
    for (const v of el.querySelectorAll(".scard .v")) { const s = v.querySelector("small"); if (s) s.hidden = false; if (s && v.scrollWidth > v.clientWidth + 1) s.hidden = true; } // a narrow column: the figure alone (the bar and the label say the rest)
  }
  // the bar's own setting controls: cutting height on a slider, the mowing mode as segments
  _dockSet(ph) {
    const t = this.t, on = this.online, H = (this._hass && this._hass.states) || {};
    const he = this._setEnt("height"), hs = he && H[he], hg = this.$(".hgt"), r = this.$(".hr");
    hg.classList.toggle("hidden", !hs); // an entity that exists shows, its unknown value as "—"
    if (hs) {
      const A = hs.attributes || {}, U = A.unit_of_measurement, unk = BAD.has(hs.state) || !Number.isFinite(+hs.state), mm = U === "cm" ? .1 : 1, v = unk ? null : +hs.state, // no min/max (a read-only sensor): the A1 Pro's 30-70 mm
        min = Number.isFinite(+A.min) && A.min != null ? +A.min : Math.min(v ?? 30 * mm, 30 * mm), max = Number.isFinite(+A.max) && A.max != null ? +A.max : Math.max(v ?? 70 * mm, 70 * mm);
      hg.querySelector(".hh span").textContent = t.height; r.setAttribute("aria-label", t.height);
      for (const [k, x] of [["min", min], ["max", max], ["step", +A.step || 5 * mm]]) if (r.getAttribute(k) !== String(x)) r.setAttribute(k, x);
      r.disabled = !on || unk || !this._writable(he); r.classList.toggle("sending", !!this._pend["set:" + he]); r.classList.toggle("unk", unk); ariaDis(r, r.disabled);
      if (!this._hDrag) { r.value = v ?? min; hg.querySelector(".hh b").textContent = unk ? UNK : this._hfmt(v, U); }
      r.style.setProperty("--p", unk ? "0%" : ((+r.value - min) / ((max - min) || 1) * 100).toFixed(1) + "%");
      const st = U === "cm" ? 1 : U === "mm" ? 10 : (max - min) / 4, n = Math.round((max - min) / st), tk = []; // the scale: every centimetre, units on the ends
      for (let i = 0; i <= n && n <= 8; i++) { const x = min + i * st; tk.push(i === 0 || i === n ? this._hfmt(x, U) : this.n(U === "mm" ? x / 10 : x, 1)); }
      const th = (tk.length ? tk : [this._hfmt(min, U), this._hfmt(max, U)]).map((x) => `<span>${esc(x)}</span>`).join(""), ht = hg.querySelector(".ht"); if (ht.innerHTML !== th) ht.innerHTML = th;
    }
    const me = this._setEnt("mode"), ms = me && H[me], dm = this.$(".dmode");
    let html = "";
    if (ms && BAD.has(ms.state)) html = `<div class="seg" role="radiogroup" aria-label="${esc(t.mode)}"><span class="lg well"></span><span class="lg lens"></span><button class="t" role="radio" aria-checked="false" aria-label="${esc(t.mode)}: —" disabled>—</button></div>`; // known to exist, value not yet
    else if (ms) {
      const v = ms.state, wr = this._writable(me), opts = wr && Array.isArray((ms.attributes || {}).options) ? ms.attributes.options : [v]; // read-only: the current mode only (its options are not published)
      html = `<div class="seg" role="radiogroup" aria-label="${esc(t.mode)}"><span class="lg well"></span><span class="lg lens"></span>${opts.map((o) => `<button class="t${o === v ? " on" : ""}${this._pend["set:" + me] ? " sending" : ""}" role="radio" aria-checked="${o === v}" data-act="opt" data-e="${me}" data-o="${esc(o)}"${on && wr ? "" : " disabled aria-disabled=\"true\""}>${esc(t["m_" + o] || nice(o))}</button>`).join("")}</div>`;
    }
    dm.classList.toggle("hidden", !html);
    if (dm.dataset.h !== html) { dm.dataset.h = html; dm.innerHTML = html; }
  }
  _liveLoop() { // optional: the add-on's /api/garden (trail, obstacles, zone status) from a URL the browser can reach
    clearTimeout(this._liveT); const url = this._cfg && this._cfg.garden_url; if (!url || !this.isConnected) return;
    fetch(url, { credentials: "same-origin" }).then((r) => (r.ok ? r.json() : null)).then((j) => { if (j && typeof j === "object") { this._live = j; this._update(); } }).catch((e) => console.warn("mower-glass-card: garden_url", e && e.message))
      .finally(() => { this._liveT = setTimeout(() => this._liveLoop(), ["mowing", "returning"].includes(this._phase()) ? 15000 : 120000); });
  }

  // ---------- panels ----------
  _settings() {
    const t = this.t, on = this.online, pane = this.$(".pane.settings"), lb = { edge: t.edge_c, obstacle: t.lidar, lift: t.lift_s, child: t.child_s, recharge: t.recharge_at, resume_at: t.resume_at }, out = [];
    if (this._typing(pane)) return;
    for (const [g, keys] of GROUPS) {
      const rows = [];
      for (const k of keys) {
        const e = this._setEnt(k), s = e && this._hass && this._hass.states[e]; if (!s) continue;
        const dom = e.split(".")[0], v = s.state, A = s.attributes || {}, bad = BAD.has(v), pend = !!this._pend["set:" + e], name = lb[k] || t["x_" + k] || t[k], snd = pend ? " sending" : "", dis = on ? "" : " disabled";
        const writable = this._writable(e); // commands off in the add-on: read only
        const unit = A.unit_of_measurement ? " " + A.unit_of_measurement : "", opt = (o) => t["m_" + o] || t["dir_" + o] || nice(o) + (/^obs_/.test(k) ? " cm" : "");
        const shown = bad ? "–" : dom === "switch" || dom === "binary_sensor" ? (v === "on" ? t.on : t.off) : dom === "number" || /^-?\d+(\.\d+)?$/.test(v) ? this.n(+v, 1) + (k === "angle" ? "°" : unit) : opt(v);
        const sub = k === "dnd" && A.start && A.end && !this._setEnt("dnd_win") ? `${A.start}–${A.end}` : "";
        const head = `<div class="tx"><b>${esc(name)}</b>${sub || !writable ? `<small>${esc([sub, !writable && t.ro].filter(Boolean).join(" · "))}</small>` : ""}</div>`;
        if (!writable) { rows.push(`<div class="lg tile">${head}<span class="val">${esc(shown)}</span></div>`); continue; }
        if (dom === "switch") rows.push(`<div class="lg tile">${head}<button class="tog${snd}" role="switch" aria-checked="${v === "on"}" aria-label="${esc(name)}" data-act="tog" data-e="${e}"${dis}><i></i></button></div>`);
        else if (dom === "text") { const w = v.split("-"); rows.push(`<div class="lg tile wrap">${head}<div class="win" data-e="${e}">${[t.from, t.to].map((l, i) => `<span>${esc(l)}</span><input class="inp${snd}" type="time" value="${esc(w[i] || "")}" aria-label="${esc(`${name}, ${l}`)}"${dis}>`).join("")}</div></div>`); }
        else if (dom === "number") {
          const step = STEP[k] || +A.step || 1, min = Number.isFinite(+A.min) ? +A.min : -Infinity, max = Number.isFinite(+A.max) ? +A.max : Infinity, cur = +v, r = (x) => Math.round(x * 1000) / 1000, lo = STEP[k] ? Math.max(min, cur - step) : cur - step, hi = STEP[k] ? Math.min(max, cur + step) : cur + step;
          rows.push(`<div class="lg tile">${head}<div class="step${snd}"><button class="lg round" data-act="num" data-e="${e}" data-v="${r(lo)}" aria-label="${esc(t.lower)}"${on && lo >= min && lo < cur ? "" : " disabled"}>−</button><span class="val">${esc(shown)}</span><button class="lg round" data-act="num" data-e="${e}" data-v="${r(hi)}" aria-label="${esc(t.higher)}"${on && hi <= max && hi > cur ? "" : " disabled"}>+</button></div></div>`);
        } else {
          const opts = Array.isArray(A.options) ? A.options : [v];
          if (opts.length > 4) rows.push(`<div class="lg tile">${head}<select class="inp${snd}" data-e="${e}" aria-label="${esc(name)}"${dis}>${opts.map((o) => `<option value="${esc(o)}"${o === v ? " selected" : ""}>${esc(opt(o))}</option>`).join("")}</select></div>`);
          else rows.push(`<div class="lg tile col"><div class="hd">${head}</div><div class="seg" role="radiogroup" aria-label="${esc(name)}"><span class="lg well"></span><span class="lg lens"></span>${opts.map((o) => `<button class="t${o === v ? " on" : ""}${snd}" role="radio" aria-checked="${o === v}" data-act="opt" data-e="${e}" data-o="${esc(o)}"${dis}>${esc(opt(o))}</button>`).join("")}</div></div>`);
        }
      }
      if (rows.length) out.push(`<div class="sec"><b class="t">${esc(t[g])}</b></div><div class="list">${rows.join("")}</div>`);
    }
    out.push(this._mapRows(), this._actRows());
    const fw = this.ok("firmware") ? `<div class="fw t">${esc(fill(t.firmware, { v: this.sv("firmware") }))}</div>` : "";
    const html = `${out.join("") || `<div class="list"><div class="lg empty"><b>${esc(t.no_set_t)}</b><span>${esc(t.no_set)}</span></div></div>`}${fw}`;
    if (pane.dataset.h !== html) { pane.dataset.h = html; pane.innerHTML = html; }
  }
  // ---------- the add-on's buttons ----------
  _actOk(k, ph) { const s = this._hass.states[this._btn(ACTS.find((a) => a[0] === k)[1])]; return !!s && s.state !== "unavailable" && this.online && (k === "clear" ? ph === "error" || (this.attr("problem", "active") || []).length > 0 : k === "stopret" ? ph === "returning" : k === "make3d" ? ["docked", "charging"].includes(ph) : true); }
  _actRows() {
    const t = this.t, ph = this._phase(), H = (this._hass && this._hass.states) || {}, rows = ACTS.filter(([, n]) => H[this._btn(n)]).map(([k]) => `<div class="lg tile"><div class="tx"><b>${esc(t["ac_" + k])}</b></div><button class="lg abtn" data-act="act" data-k="${k}" data-pk="act:${k}" aria-label="${esc(t["ac_" + k])}"${this._actOk(k, ph) ? "" : " disabled"}>${esc(t[`ac_${k}_b`])}</button></div>`);
    return rows.length ? `<div class="sec"><b class="t">${esc(t.grp_act)}</b></div><div class="list">${rows.join("")}</div>` : "";
  }
  _action(k, ph) {
    if (!this._actOk(k, ph)) return; const t = this.t, e = this._btn(ACTS.find((a) => a[0] === k)[1]), run = () => this.call("act:" + k, "button", "press", {}, { entity_id: e });
    if (k === "make3d") this._ask({ h: t.ask_3d, p: t.ask_3d_p, ok: t.ac_make3d_b, start: true, run }); else run();
  }
  _ask(d) { this._dlg = { kind: "ask", ...d }; this._update(); this._focusDlg(); }
  // ---------- the map's own items: list, add, delete, name ----------
  _mapList0() { const t = this.t, n = {}, G = this._G || {}; // numbered by kind, as the mower gives them no name
    return [...(G.nogo || []).map((q) => [(q.poly || []).length === 2 ? "wall" : "nogo", q]), ...(G.spots || []).map((q) => ["spot", q]), ...(G.points || []).map((q) => ["point", q])].filter(([, q]) => q && Number.isInteger(q.id)).map(([k, q]) => ({ k, id: q.id, name: `${t["mp_" + k]} ${(n[k] = (n[k] || 0) + 1)}` })); }
  _mapBusy(ph = this._phase()) { return !["docked", "charging", "idle"].includes(ph); }
  _mapRows() {
    if (!this.st("map_items") || !this._M) return ""; const t = this.t, ed = this.attr("map_items", "can_edit") === true, off = !this.online || this._mapBusy() ? " disabled" : "", go = this._canStart() ? "" : " disabled", cmd = !!(this.feat & F_START);
    const bt = (d, l, dis, c = "") => `<button class="lg abtn${c}" data-act="mapi" ${d} data-pk="map"${dis}>${esc(l)}</button>`;
    const rows = ed ? this._M.zones.map((z) => `<div class="lg tile wrap"><div class="tx"><b>${esc(t.zone)} ${esc(z.id)}</b></div><input class="inp nm" data-z="${esc(z.id)}" maxlength="24" value="${esc(z.name)}" aria-label="${esc(fill(t.mp_name, { z: z.name }))}"${off}></div>`) : [];
    for (const q of this._mapList0()) { const b = (cmd && q.k === "spot" ? bt(`data-m="mow" data-id="${q.id}"`, t.mp_mow, go) : "") + (cmd && q.k === "point" ? bt(`data-m="go" data-id="${q.id}"`, t.mp_go, go) : "") + (ed ? bt(`data-m="del" data-k="${q.k}" data-id="${q.id}" aria-label="${esc(`${t.mp_del}: ${q.name}`)}"`, t.mp_del, off, " del") : "");
      rows.push(`<div class="lg tile wrap"><div class="tx"><b>${esc(q.name)}</b></div>${b ? `<div class="abtns">${b}</div>` : ""}</div>`); }
    if (ed) rows.push(`<div class="lg tile col"><div class="hd"><div class="tx"><b>${esc(t.mp_add)}</b></div></div><div class="abtns">${["nogo", "wall", "spot", "point"].map((k) => bt(`data-m="add" data-k="${k}"`, t["mp_" + k], off)).join("")}</div></div>`);
    return `<div class="sec"><b class="t">${esc(t.grp_map)}</b></div><div class="list">${rows.join("")}</div>${ed ? "" : `<div class="fw">${esc(t.mp_off)}</div>`}`;
  }
  _mePts() { // the draft's corners in mm; a line has two ends, a point is itself
    const { k, x, y, w, l, r } = this._me, a = r * Math.PI / 180, c = Math.cos(a), n = Math.sin(a), P = (u, v) => [Math.round(x + u * c - v * n), Math.round(y + u * n + v * c)];
    return k === "point" ? [P(0, 0)] : k === "wall" ? [P(-l / 2, 0), P(l / 2, 0)] : [P(-l / 2, -w / 2), P(l / 2, -w / 2), P(l / 2, w / 2), P(-l / 2, w / 2)];
  }
  _mapTool(d, ph) {
    const t = this.t, id = +d.id, E = this._me, can = this.attr("map_items", "can_edit") === true && this.online && !this._mapBusy(ph), q = this._mapList0().find((x) => x.id === id && (!d.k || x.k === d.k));
    if (d.m === "mow") { if (this._canStart(ph)) { this._dlg = { kind: "spots", spots: [id] }; this._update(); this._focusDlg(); } return; }
    if (d.m === "go") { if (q) this._ask({ h: fill(t.mp_go_q, { z: q.name }), p: "", ok: t.mp_go, start: true, run: () => this._cmd("start", { action: "go_to_point", points: [id] }) }); return; }
    if (d.m === "x") { this._me = null; this._update(true); return; }
    if (!can) return;
    if (d.m === "del") { if (q) this._ask({ h: fill(t.mp_del_q, { z: q.name }), p: t.mp_del_p, ok: t.mp_del, danger: true, run: () => this._cmd("map", { action: "delete_item", id, type: q.k === "wall" ? "nogo" : q.k }) }); return; }
    if (d.m === "add") { const z = this._M.zones[0]; this._me = { k: d.k, x: z ? z.lx : (this._M.minX + this._M.maxX) / 2, y: z ? z.ly : (this._M.minY + this._M.maxY) / 2, w: 2000, l: d.k === "wall" ? 3000 : 2000, r: 0 }; this._ngOn = true; this._vz = 1; this._vx = this._vy = 0; if (this._phone) this._setPtab("map"); else this._setTab("map"); return; }
    if (!E) return;
    if (d.m === "w" || d.m === "l") E[d.m] = Math.max(500, Math.min(20000, E[d.m] + +d.v)); else if (d.m === "r") E.r = (E.r + 15) % 180;
    else if (d.m === "save" && this._meOk()) { const pts = this._mePts();
      if (this._cmd("map", E.k === "point" ? { action: "set_maintenance_point", point: pts[0] } : E.k === "spot" ? { action: "set_spot_area", points: pts } : { action: "set_nogo", shape: E.k === "wall" ? "line" : "rectangle", points: pts })) this._me = null; }
    this._update(true);
  }
  _meOk() { return this._me.k === "nogo" || this._me.k === "wall" || !!this._zoneAt(this._me); } // a spot or a point off the lawn is no use
  _meBar(ph) {
    const el = this.$(".mebar"), E = this._me, t = this.t; if (E && this._tab !== "map") this._me = null; const e = this._me;
    const host = this.$(this._phone ? ".garden" : ".pane.map"), was = el.hidden; // beside the map where there is room for it, over its foot on a phone
    if (el.parentNode !== host) { if (this._phone) host.append(el); else host.querySelector(".mslot").after(el); }
    el.hidden = !e; this.$(".garden").classList.toggle("editing", !!e); this.$(".pane.map").classList.toggle("editing", !!e); if (was !== el.hidden && !this._phone) { cancelAnimationFrame(this._raf); this._raf = requestAnimationFrame(() => this._full()); } if (!e) { if (el.dataset.h) { el.innerHTML = ""; delete el.dataset.h; } return; }
    const st = (m, l) => `<div class="sl"><span>${esc(l)}</span><div class="step"><button class="lg round" data-act="mapi" data-m="${m}" data-v="-500" aria-label="${esc(`${l}: ${t.lower}`)}">−</button><span class="val" aria-label="${esc(l)}">${this.n(e[m] / 1000, 1)} m</span><button class="lg round" data-act="mapi" data-m="${m}" data-v="500" aria-label="${esc(`${l}: ${t.higher}`)}">+</button></div></div>`;
    const busy = this._mapBusy(ph), ok = this.online && !busy && this._meOk();
    const html = `<div class="mt"><b>${esc(t["mp_" + e.k])}</b><small>${esc(busy ? t.mp_busy : this._meOk() ? t.mp_hint : t.mp_lawn)}</small></div>${e.k === "point" ? "" : st("l", t.mp_l) + (e.k === "wall" ? "" : st("w", t.mp_w)) + `<button class="lg abtn" data-act="mapi" data-m="r">${esc(t.mp_turn)}</button>`}<button class="lg abtn" data-act="mapi" data-m="x">${esc(t.cancel)}</button><button class="lg tint abtn" data-act="mapi" data-m="save" data-pk="map"${ok ? "" : " disabled"}>${esc(t.mp_save)}</button>`;
    if (el.dataset.h !== html) { el.dataset.h = html; el.innerHTML = html; el.setAttribute("aria-label", t["mp_" + e.k]); }
  }
  // ---------- schedule: plan on/off, add and delete runs ----------
  _planOk(p) { return Number.isInteger(p.slot) && Array.isArray(p.tasks) && p.tasks.every((x) => DAY_L.includes(x.day) && ["all_area", "zones", "edges"].includes(x.type || "all_area")); }
  _planBody(p) { return p.tasks.map((x) => ({ days: [x.day], start: x.start, mode: x.type || "all_area", ...(x.type === "zones" ? { zones: x.zones || [] } : x.type === "edges" ? { edges: x.edges || [] } : {}) })); }
  _planTap(d, ph) {
    const t = this.t, slot = +d.s, p = this._plans().find((q) => q.slot === slot), E = this._ed, can = this.attr("schedule", "can_edit") === true && this.online && !["mowing", "paused", "returning"].includes(ph);
    if (!p) return; const nm = p.name || fill(t.sch_name, { n: slot + 1 }), send = (tasks) => this._cmd("plan:" + slot, { action: "set_schedule_tasks", slot: slot + 1, tasks }); // commands count plans from 1, the sensor from 0
    if (d.m === "on") { const e = this._planSw(slot); if (!this._writable(e)) return; const run = (s) => () => this.call("set:" + e, "switch", s, {}, { entity_id: e }); if (p.enabled) run("turn_off")(); else this._ask({ h: fill(t.sc_on_q, { z: nm }), p: t.sc_on_p, ok: t.sc_turn, run: run("turn_on") }); return; }
    if (d.m === "x") this._ed = null;
    else if (!can || !this._planOk(p)) return;
    else if (d.m === "add") this._ed = { slot, days: [], start: "09:00", zones: [] };
    else if (d.m === "del") { const x = p.tasks[+d.i], at = JSON.stringify(x); if (x) this._ask({ h: t.sc_del_q, p: `${t["d_" + x.day.slice(0, 3)]} ${x.start}`, ok: t.mp_del, danger: true, run: () => { const c = this._plans().find((q) => q.slot === slot), i = c && this._planOk(c) ? c.tasks.findIndex((q) => JSON.stringify(q) === at) : -1; if (i >= 0) send(this._planBody({ tasks: c.tasks.filter((_, j) => j !== i) })); } }); return; }
    else if (!E) return;
    else if (d.m === "day") { const i = E.days.indexOf(d.v); i >= 0 ? E.days.splice(i, 1) : E.days.push(d.v); }
    else if (d.m === "zone") { if (d.v === "all") E.zones = []; else { const i = E.zones.indexOf(+d.v); i >= 0 ? E.zones.splice(i, 1) : E.zones.push(+d.v); } }
    else if (d.m === "save" && !this._edWhy(p)) { if (send([...this._planBody(p), { days: DAY_L.filter((x) => E.days.includes(x)), start: E.start, mode: E.zones.length ? "zones" : "all_area", ...(E.zones.length ? { zones: E.zones.slice() } : {}) }])) this._ed = null; }
    this._update();
  }
  _planSw(slot) { return `switch.${this._cfg.entity_prefix || "dreame_a1_pro"}_set_schedule_${slot + 1}`; }
  _edWhy(p) { const E = this._ed, t = this.t; return !E.days.length || !/^\d\d:\d\d$/.test(E.start) ? t.sc_nodays : E.days.some((d) => { const q = p.tasks.filter((x) => x.day === d); return q.length > 1 || q.some((x) => x.start === E.start); }) ? t.sc_two : ""; }
  _planEdit(p) { // under a plan's row: its runs one by one, the form for a new one
    const t = this.t, ed = this.attr("schedule", "can_edit") === true, dis = this.online && !["mowing", "paused", "returning"].includes(this._phase()) ? "" : " disabled", E = this._ed && this._ed.slot === p.slot ? this._ed : null, pk = `data-act="plan" data-s="${p.slot}"`;
    if (!ed) return ""; if (!this._planOk(p)) return `<div class="fw">${esc(t.sc_unread)}</div>`;
    const rows = p.tasks.map((x, i) => `<div class="drow"><span>${esc(`${t["d_" + x.day.slice(0, 3)]} ${x.start}`)} <small>${esc(x.type === "zones" ? (x.zones || []).map((z) => this._zname(z)).join(" · ") : x.type === "edges" ? t.r_edges : t.whole)}</small></span><button class="abtn del" ${pk} data-m="del" data-i="${i}" data-pk="plan:${p.slot}" aria-label="${esc(t.sc_del)}"${dis}>${esc(t.mp_del)}</button></div>`).join("");
    if (!E) return `<div class="lg tile dlist">${rows}<div class="drow"><button class="lg abtn" ${pk} data-m="add" data-pk="plan:${p.slot}"${dis}>${esc(t.sc_add)}</button></div></div>`;
    const why = this._edWhy(p), chip = (m, v, l, on) => `<button class="lg${on ? " on" : ""}" ${pk} data-m="${m}" data-v="${esc(v)}" aria-pressed="${on}">${esc(l)}</button>`, Z = this._M ? this._M.zones : [];
    return `<div class="lg tile dlist">${rows}<div class="sched" style="padding:12px 0"><div class="dayc" role="group" aria-label="${esc(t.sc_days)}">${DAY_L.map((d) => chip("day", d, t["d_" + d.slice(0, 3)], E.days.includes(d))).join("")}</div><div class="win"><span>${esc(t.sc_time)}</span><input class="inp" type="time" value="${esc(E.start)}" aria-label="${esc(t.sc_time)}"></div>${Z.length > 1 ? `<div class="dayc" role="group" aria-label="${esc(t.zm_zones)}">${chip("zone", "all", t.all_zones, !E.zones.length)}${Z.map((z) => chip("zone", z.id, z.name, E.zones.includes(z.id))).join("")}</div>` : ""}${why ? `<div class="err" role="status">${esc(why)}</div>` : ""}<div class="abtns"><button class="lg abtn" ${pk} data-m="x">${esc(t.cancel)}</button><button class="lg tint abtn" ${pk} data-m="save" data-pk="plan:${p.slot}"${why || dis ? " disabled" : ""}>${esc(t.mp_save)}</button></div></div></div>`;
  }
  _schedule() {
    const t = this.t, pane = this.$(".pane.schedule .plist"); if (this._typing(pane)) return; let list = this._plans();
    if (typeof list === "string") { try { list = JSON.parse(list); } catch (e) { list = null; } }
    list = Array.isArray(list) ? list.filter((s) => s && typeof s === "object") : [];
    const days = (d) => {
      if (typeof d === "string") d = d.split(/[ ,]+/);
      if (!Array.isArray(d) || !d.length) return "";
      const k = d.map((x) => (typeof x === "number" ? DAYS[(x + 6) % 7] : String(x).slice(0, 3).toLowerCase())).filter((x) => DAYS.includes(x));
      return k.length === 7 ? t.every_day : DAYS.filter((x) => k.includes(x)).map((x) => t["d_" + x]).join(" ");
    };
    const rows = list.map((s, i) => {
      const off = s.enabled === false || s.enabled === "off", time = [s.start || s.time, s.end].filter(Boolean).join("–");
      const zones = Array.isArray(s.zones) && s.zones.length ? s.zones.map((z) => this._zname(z)).join(" · ") : t.whole;
      const nm = s.name || fill(t.sch_name, { n: i + 1 }), none = Array.isArray(s.tasks) && !s.tasks.length; // a plan without a run: its name leads
      const small = (none ? [t.no_plan, off && t.sch_off] : [nm, days(s.days), zones, off && t.sch_off]).filter(Boolean).join(" · ");
      const e = Number.isInteger(s.slot) && this._planSw(s.slot), sw = e && this._writable(e) ? `<button class="tog${this._pend["set:" + e] ? " sending" : ""}" role="switch" aria-checked="${!off}" aria-label="${esc(s.name || fill(t.sch_name, { n: i + 1 }))}" data-act="plan" data-m="on" data-s="${s.slot}"${this.online && (!off || (s.tasks && s.tasks.length)) ? "" : " disabled"}><i></i></button>` : "";
      return `<div class="lg tile sch${off ? " off" : ""}"><i class="dot"></i><div class="tx"><b>${esc(none ? nm : time || "–")}</b><small>${esc(small)}</small></div>${sw}</div>${Array.isArray(s.tasks) ? this._planEdit(s) : ""}`;
    });
    const hint = list.some((s) => Number.isInteger(s.slot)) && this.attr("schedule", "can_edit") === false ? `<div class="fw">${esc(t.sc_off)}</div>` : "";
    const html = `<div class="list">${rows.join("") || `<div class="lg empty"><b>${esc(t.sch_empty_t)}</b><span>${esc(t.sch_empty)}</span></div>`}</div>${hint}`;
    if (pane.dataset.h !== html) { pane.dataset.h = html; pane.innerHTML = html; }
  }
  _plans() {
    let list = this.attr("schedule", "schedules");
    if (typeof list === "string") { try { list = JSON.parse(list); } catch (e) { list = null; } }
    if (!Array.isArray(list)) { const pl = this.attr("schedule", "plans"); list = Array.isArray(pl) ? pl.filter((q) => q && typeof q === "object").map((q) => { const ts = Array.isArray(q.tasks) ? q.tasks.filter((x) => x && typeof x === "object") : [];
      return { slot: q.slot, name: q.name, enabled: q.enabled, start: ts[0] && ts[0].start, days: [...new Set(ts.map((x) => x.day))], zones: [...new Set(ts.flatMap((x) => (Array.isArray(x.zones) ? x.zones : [])))], tasks: Array.isArray(q.tasks) ? ts : null }; }) : []; }
    return list;
  }
  // the next enabled run from now: [day key, "HH:MM", plan name] or null; a 0.3 plan's tasks each keep their own day and start
  _nextRun() {
    const now = new Date(), dk = (now.getDay() + 6) % 7, mins = now.getHours() * 60 + now.getMinutes(); let best = null;
    for (const p of this._plans()) {
      if (!p || p.enabled === false || p.enabled === "off") continue;
      for (const s of Array.isArray(p.tasks) && p.tasks.length ? p.tasks.map((x) => ({ start: x.start, days: [x.day] })) : [p]) {
        const tm = String(s.start || s.time || "").match(/^(\d{1,2}):(\d{2})/); if (!tm) continue;
        let d = s.days; if (typeof d === "string") d = d.split(/[ ,]+/); if (!Array.isArray(d) || !d.length) d = DAYS;
        const m = +tm[1] * 60 + +tm[2];
        for (const x of d) { const i = typeof x === "number" ? (x + 6) % 7 : DAYS.indexOf(String(x).slice(0, 3).toLowerCase()); if (i < 0) continue;
          let w = ((i - dk + 7) % 7) * 1440 + m - mins; if (w <= 0) w += 7 * 1440;
          if (!best || w < best[0]) best = [w, DAYS[i], tm[1].padStart(2, "0") + ":" + tm[2], p.name || ""]; }
      }
    }
    return best && best.slice(1);
  }
  _runs() {
    const r = this.attr("history", "runs") || this.attr("history", "history");
    return (Array.isArray(r) ? r.filter((x) => x && typeof x === "object") : []).map((x) => ({ ...x, start: typeof x.start === "number" && x.start < 1e12 ? x.start * 1000 : x.start, minutes: x.minutes ?? x.duration_min }));
  }
  _carePane() {
    const t = this.t, pane = this.$(".pane.care"), parts = CARE.filter(([, s]) => this.ok(s)), dbm = this.ok("wifi_signal") ? this.num("wifi_signal") : +this.attr("task", "wifi_dbm");
    const tone = (k, v) => v < 15 ? "err" : k === "blades" ? "warn" : "ok"; // the blades in amber, as on their card on the left
    const part = ([k, s]) => { const v = Math.max(0, Math.min(100, this.num(s))), hl = LIFE_H[s] ? fill(t.h_left_s, { n: this.n(v / 100 * LIFE_H[s]) }) : "";
      return `<div class="lg tile cpart t-${tone(k, v)}" data-k="${k}"><div class="tx"><b>${esc(t[k])}</b>${hl ? `<small>${esc(hl)}</small>` : ""}</div><span class="val">${Math.round(v)} %</span><i class="b2"><i style="width:${v.toFixed(1)}%"></i></i></div>`; };
    const dev = [this.ok("firmware") && [t.fw_s, this.sv("firmware")], this.online && Number.isFinite(dbm) && dbm < 0 && [t.signal, `${dbm} dBm · ${dbm >= -70 ? t.sig_good : dbm >= -80 ? t.sig_fair : t.sig_weak}`]].filter(Boolean)
      .map(([a, v]) => `<div class="drow"><span>${esc(a)}</span><span class="val">${esc(v)}</span></div>`);
    // the underside photo, when the card has one: numbered markers on the blade disc and the wheels, a card for each under it (on a tablet it takes the mower's place on the stage)
    const ui = this._img("underside"), ua = { ...UNDER_AT, ...(this._cfg.underside_labels || {}) }, ul = [], uc = [], us2 = [];
    const mark = (k, n, sk, title, sub) => { if (!this.ok(sk)) return; const v = Math.max(0, Math.min(100, this.num(sk))), tn = tone(k, v), full = k === "wheels" ? CHECK_H : LIFE_H[sk]; let P = ua[k]; if (!Array.isArray(P)) return; if (!Array.isArray(P[0])) P = [P]; // one marker per point the config gives
      for (const p of P) ul.push(`<button class="hl um t-${tn}" data-act="upart" data-k="${k}" data-x="${+p[0]}" data-y="${+p[1]}" style="left:${+p[0]}%;top:${+p[1]}%" tabindex="-1" aria-hidden="true"><b>${n}</b></button>`);
      const sr = k === "blades" ? 16.5 : 13, at = P.length === 1 && k === "wheels" ? [P[0], [100 - P[0][0], P[0][1]]] : P; // one wheel marked: its twin lights up with it
      us2.push(`<img class="uspot" data-k="${k}" src="${esc(ui.src)}" alt="" aria-hidden="true" style="transform-origin:${+P[0][0]}% ${+P[0][1]}%;--sp:${at.map((p) => `radial-gradient(circle closest-side at center,#000 88%,transparent) ${((+p[0] - sr) / (100 - 2 * sr) * 100).toFixed(2)}% ${((+p[1] - sr) / (100 - 2 * sr) * 100).toFixed(2)}%/${2 * sr}% ${2 * sr}% no-repeat`).join(",")}">`);
      uc.push(`<button class="lg panel ucard t-${tn}" data-act="upart" data-k="${k}" aria-pressed="false" aria-label="${esc(`${fill(t.show_on, { p: `${n}. ${title}` })}. ${Math.round(v)} %, ${sub}`)}"><div class="uh"><i>${n}</i><span>${esc(title)}</span></div><b>${Math.round(v)} %</b><i class="b2"><i style="width:${v.toFixed(1)}%"></i></i><small>${esc(sub)}</small>${full ? `<small class="more">${esc(fill(t.h_used, { a: this.n((100 - v) / 100 * full), b: this.n(full) }))}</small>` : ""}</button>`); };
    if (ui) { mark("blades", 1, "blades_left", fill(t.blades_x, { n: +this._cfg.blade_count || 3 }), fill(t.h_left, { n: this.n(this.num("blades_left") / 100 * LIFE_H.blades_left) }));
      mark("wheels", uc.length + 1, "maintenance_left", t.wheels, t.maint); }
    const under = ui ? `<div class="under"><div class="uwrap" style="aspect-ratio:${ui.naturalWidth}/${ui.naturalHeight}"><img class="uall" src="${esc(ui.src)}" alt="">${us2.join("")}<div class="uls">${ul.join("")}</div></div>${uc.length ? `<div class="ucards">${uc.join("")}</div>` : ""}</div>` : "";
    const onStage = this.$(".stage").classList.contains("under"), us = this.$(".ustage");
    const uh = onStage ? under : ""; if (us.dataset.h !== uh) { us.dataset.h = uh; us.innerHTML = uh; }
    const html = (onStage ? "" : under) + (parts.length ? `<div class="sec"><b class="t">${esc(t.parts)}</b><em class="t">${esc(t.parts_s)}</em></div><div class="list">${parts.map(part).join("")}</div>` : "")
      + (dev.length ? `<div class="sec"><b class="t">${esc(t.device)}</b></div><div class="lg tile dlist">${dev.join("")}</div>` : "");
    if (pane.dataset.h !== html) { pane.dataset.h = html; pane.innerHTML = html; }
    for (const u of this.$$(".under")) { const k = u.querySelector(`.ucard[data-k="${this._upart}"]`) ? this._upart : ""; u.dataset.on = k;
      for (const e of u.querySelectorAll("[data-k]")) { e.classList.toggle("on", e.dataset.k === k); if (e.matches(".ucard")) e.setAttribute("aria-pressed", String(e.dataset.k === k)); } }
    this._fitUnder();
  }
  // History: the last seven days (the glance), the runs, the lifetime totals
  _history() {
    const t = this.t, el = this.$(".pane.history .hist"), lang = this.lang;
    const stat = (k, lbl, f) => this.ok(k) ? `<div class="stat"><b>${f(this.num(k))}</b><span>${esc(lbl)}</span></div>` : "";
    const stats = [stat("total_area", t.tot_area, (v) => `${this.n(v)}<u> m²</u>`), stat("total_time", t.tot_time, (v) => `${this.n(v)}<u> h</u>`), stat("total_tasks", t.tot_tasks, (v) => this.n(v))].join("");
    const runs = this._sortedRuns().slice(0, 8).map((r) => {
      const d = new Date(r.start), when = isNaN(d) ? String(r.start || "") : d.toLocaleString(lang, { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
      const z = Array.isArray(r.zones) && r.zones.length ? r.zones.map((x) => this._zname(x)).join(" · ") : t.whole;
      const z2 = [Array.isArray(r.zones) && r.zones.length ? z : r.mode ? t["r_" + r.mode] || nice(r.mode) : z, r.result && r.result !== "finished" && (t["r_" + r.result] || nice(r.result))].filter(Boolean).join(" · ");
      return `<div class="lg tile"><div class="tx"><b>${esc(when)}</b><small>${esc(z2)}</small></div><span class="val">${[Number.isFinite(+r.area_m2) && r.area_m2 !== null && `${this.n(+r.area_m2)} m²`, Number.isFinite(+r.minutes) && r.minutes !== null && `${Math.round(r.minutes)} min`].filter(Boolean).map(esc).join(" · ")}</span></div>`;
    });
    const html = (runs.length ? `<div class="sec"><b class="t">${esc(t.runs)}</b><em class="t">${esc(t.runs_s)}</em></div><div class="list">${runs.join("")}</div>` : "")
      + (stats ? `<div class="sec"><b class="t">${esc(t.life)}</b><em class="t">${esc(t.life_s)}</em></div><div class="stats">${stats}</div>` : "");
    if (el.dataset.h !== html) { el.dataset.h = html; el.innerHTML = html; }
  }
  // the Mow tab: the live view's caption, the zones' heading with All zones, the options
  _mowPane(ph) {
    const t = this.t, M = this._M, H = (this._hass && this._hass.states) || {}, on = this.online, run = ["mowing", "paused", "returning"].includes(ph);
    const z = run && this._zoneAt(this._pos()), pg = run ? this._prog() : null, tz = this._taskZones();
    this.$(".sec.live b").textContent = run ? t.live : t.garden;
    this.$(".sec.live em").textContent = run ? [z ? z.name : tz.length ? this._zonesText(tz) : t.whole, pg != null && this._pctText(pg)].filter(Boolean).join(" · ") : M ? `${this._zn(M.zones.length)} · ${this.n(M.area)} m²` : "";
    const zs = this.$(".sec.zs"), zh = `<b class="t">${esc(t.zm_zones)}</b><em class="t">${esc(t.zp_tap)}</em>`; if (zs.dataset.h !== zh) { zs.dataset.h = zh; zs.innerHTML = zh; }
    zs.classList.toggle("hidden", !M || !M.zones.length);
    this.$(".screen").classList.toggle("solo", !!M && M.zones.length === 1); // nothing to choose between: its edges and spots are chips under the mower
    const O = []; let n = 0;
    for (const [k, lb] of [["edge", t.edge_c], ["obstacle", t.lidar], ["lift", t.lift_s], ["rain", t.rain_s], ["dnd", t.dnd], ["frost", t.frost]]) {
      const e = this._setEnt(k), q = e && H[e]; if (!q) continue; const v = q.state === "on";
      if (!["on", "off"].includes(q.state)) { O.push(`<div class="lg tile ochip ro unk" role="group" aria-label="${esc(lb + ": " + t.unknown_l)}"><i></i><span>${esc(lb)}</span><b>${UNK}</b></div>`); continue; } // it exists, its state not yet known
      n += v;
      O.push(this._writable(e) ? `<button class="lg tile ochip${v ? " on" : ""}${this._pend["set:" + e] ? " sending" : ""}" data-act="tog" data-e="${e}" role="switch" aria-checked="${v}"${on ? "" : " disabled"}><i></i><span>${esc(lb)}</span></button>`
        : `<div class="lg tile ochip ro${v ? " on" : ""}"><i></i><span>${esc(lb)}</span></div>`);
    }
    const oh = O.length ? `<div class="sec"><b class="t">${esc(t.opts)}</b><em class="t">${esc(fill(t.opts_n, { n }))}</em></div><div class="ochips">${O.join("")}</div>` : "", oe = this.$(".opts");
    if (oe.dataset.h !== oh) { oe.dataset.h = oh; oe.innerHTML = oh; }
  }
  // the Map tab's layers, as chips under the map (a phone keeps its round buttons on the map): only the layers this garden has
  _layers() {
    const t = this.t, M = this._M, el = this.$(".layers"), gd = this.$(".garden"), trail = this._trailPts().reduce((a, l) => a + l.length, 0) > 1;
    gd.classList.toggle("nopath", !!this._noPath);
    const L = [trail && ["lpath", t.l_path, !this._noPath, ""], this._wifiMap() && ["wmap", t.l_wifi, !!this._wifiOn, " wbtn"], M && (M.nogo.length || M.walls.length) && ["lnogo", t.l_nogo, !!this._ngOn, ""], this._cfg.map3d && ["m3d", t.l_3d, false, " m3btn"]].filter(Boolean);
    const html = L.map(([a, lb, on, c]) => `<button class="lg tile lchip${on ? " on" : ""}${c}" data-act="${a}" ${a === "m3d" ? 'aria-haspopup="dialog"' : `aria-pressed="${on}"`}><i></i><span>${esc(lb)}</span></button>`).join("");
    el.setAttribute("aria-label", t.layers); el.classList.toggle("hidden", !L.length);
    if (el.dataset.h !== html) { el.dataset.h = html; el.innerHTML = html; }
  }
  // the Map tab's zone list: each zone, its area, when it was last mown (or that it is being mown)
  _mapList(ph) {
    const t = this.t, M = this._M, el = this.$(".mlist"), run = ["mowing", "paused", "returning"].includes(ph), cur = run && this._zoneAt(this._pos()), zs = (this._live && this._live.zone_status) || {};
    const html = M && M.zones.length ? `<div class="sec"><b class="t">${esc(t.zm_zones)}</b><em class="t">${esc(`${this._zn(M.zones.length)} · ${this.n(M.area)} m²`)}</em></div><div class="lg tile dlist">${M.zones.map((z) => { const now = cur && cur.id === z.id; // one compact row each, as the mockup: the map keeps the height
      return `<div class="drow zli${now ? " now" : ""}"><span class="zn"><i class="dot"></i><b>${esc(z.name)}</b> <small>${esc(this.n(z.area))} m²</small></span><span class="val">${esc(now ? t.z_mowing : this._lastMowed(z.id) || t.never)}</span></div>`; }).join("")}</div>` : "";
    if (el.dataset.h !== html) { el.dataset.h = html; el.innerHTML = html; }
  }
  // keep the underside labels on the picture (a hidden pane has no size: _applyTabs calls this again when it opens)
  _fitUnder() {
    const uw = this.$(".uwrap"), W = uw && uw.clientWidth, H = uw && uw.clientHeight; if (!W) return;
    for (const e of uw.querySelectorAll(".hl")) { const hw = e.offsetWidth / 2 + 2, hh = e.offsetHeight / 2 + 2;
      e.style.left = Math.max(hw, Math.min(W - hw, +e.dataset.x / 100 * W)) + "px"; e.style.top = Math.max(hh, Math.min(H - hh, +e.dataset.y / 100 * H)) + "px"; }
  }
}

if (!customElements.get("mower-glass-card")) {
  customElements.define("mower-glass-card", MowerGlassCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "mower-glass-card", name: "Mower Glass Card", description: "Dreame robot mower: garden map, zones, status and settings" });
  console.info(`%c MOWER-GLASS-CARD ${VERSION} `, "background:#1f9d3f;color:#fff;border-radius:4px");
}
