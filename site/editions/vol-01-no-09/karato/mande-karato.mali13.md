# DUNIYA: Mande Karato — Kuma-Kɔrɔ min tugu la
Kan: bam
Daminɛ: niarela_dawn
Sɛbɛn: Bamako Dugukolo-Jukɔrɔ · Bamanankan Fɔlɔ Kalan-Tulon (MALI13 Engine Flagship)
Jate: dusu=100, knots=0
Taamasyɛn: cord_unlocked=false, hidden=false, gate_open=false, bridge_active=false, parts_open=false, duel_won=false, polyglot_visited=false

## MƆGƆW
- nsan | Nsan "Kárato" | Niaréla Courier (~22) · nsàn + kárankarantɔ | sprites/nsan-pop-idle.png | sprites/nsan-portrait.png
- mama_koro | Màma Kɔrɔ | Elder Jeli & Charter Keeper (~64) | sprites/mama-koro-sprite.png |
- sentry | Seal-Keeper Sentry | Sɛrɛ's Lantern Patrol | sprites/sentry-sprite.png |
- gate_keeper | Bùlon Gate-Keeper | Niaréla Vestibule Watcher | sprites/mama-koro-sprite.png |
- kono | Kɔnɔ | Sahelian Kestrel Scout · kɔ̀nɔ | sprites/kono-sprite.png |
- dusu | Dusu | Grand Marché Rival Courier (~23) · dùsu | sprites/dusu-sprite.png |
- sere | Sɛrɛ | Chief Redactor of the Seal-Keepers (~42) · sɛ́rɛ | sprites/sentry-sprite.png |

## YƆRƆ niarela_dawn: Niaréla Sɔgɔma-Lu (Niaréla Dawn Courtyard)
@sigiyɔrɔ: Niaréla
@mɔgɔ: nsan
@kan: audio/bam/djelia_ch1_01_title.ogg
@kɔlɔ: #1F2A5C, #273268, #B9801F
@sebeni: Nsan = nsàn (2nd son)
@sebeni: Kárato = kára + -tɔ (reckless + ST)

« Nsan! Kárato! » Sigidamɔgɔ dɔ ka kan bɛ mankan Niaréla banco kɔgɔw sanfɛ. [en: "Nsan! Karato!" A neighbor's voice echoes over the sculpted banco parapets of Niaréla at dawn.]

Toron jiriw bɛ bɔ mud-brick kɔgɔw la. Kɔrɔn fɛ, Màma Kɔrɔ bɛ i kɔnɔ a ka bùlon kɔnɔ ni Kuma-Kɔrɔ juru ye. [en: Projecting toron timber poles jut from the earthen walls. To the east, Màma Kɔrɔ waits inside her vestibule with the Knotted Memory-Cord.]

- [Taa kɔrɔn fɛ, Màma Kɔrɔ ka bùlon na] -> mama_bulon | @kɛ: knot(bam-ch1-01-title); log(Nsan bɛ pan banco kɔgɔ kan ka taa Màma Kɔrɔ fɛ.)
- [Sɛgɛsɛgɛ toron jiriw ani Niaréla lu] -> niarela_dawn | @kɛ: addStat(dusu, 5); log(I bɛ toron jiriw ani sɔgɔma yelen lajɛ. Dusu +5%.)

## YƆRƆ mama_bulon: Màma Kɔrɔ ka Bùlon (Màma Kɔrɔ's Vestibule)
@sigiyɔrɔ: Niaréla
@mɔgɔ: mama_koro
@kan: audio/bam/djelia_ch1_02_clause1.ogg
@kɔlɔ: #273268, #8C3F27, #D99B32
@sebeni: I ni sɔgɔma = i + ni + sɔgɔma (2SG + and + morning)
@sebeni: bùlon = bùlon (vestibule / gatehouse)

« I ni sɔgɔma, Nsan. Kuma-kɔrɔ minɛ ka taa bùlon fɛ. » [en: "Good morning, Nsan. Take the Elder Testimony and carry it through the vestibule."]

Màma Kɔrɔ bɛ Kuma-Kɔrɔ juru (Knotted Memory-Cord) di i ma. Sɛrɛ ka kɔlɔsilikɛlaw bɛ Niaréla da tugu — i ka kan ka jigin dugukolo jukɔrɔ. [en: Màma Kɔrɔ hands you the glowing ochre Knotted Memory-Cord. Sɛrɛ's Seal-Keepers are closing Niaréla's gates — you must slip underground.]

- [Kuma-kɔrɔ juru minɛ ka jigin dugukolo jukɔrɔ] -> sentry_vault | @kan: audio/bam/djelia_ch1_02_clause1.ogg | @kɛ: knot(bam-ch1-02-clause1); addStat(knots, 1); log(Kuma-kɔrɔ juru kelen siri la i cɛ la — Knot 1/4!)

## YƆRƆ sentry_vault: Dugukolo-Jukɔrɔ Sira (Subterranean Seal-Keeper Corridor)
@sigiyɔrɔ: Niaréla Vault
@mɔgɔ: sentry
@kɔlɔ: #161A31, #1F2A5C, #D99B32
@sebeni: sira = sira (path / passage)
@sebeni: dibi = dibi (shadow / darkness)

Dugukolo suma ani gala kasa bɛ bɔ Bamako jukɔrɔ sira la. Sɛrɛ ka kɔlɔsilikɛla fitinɛ bɛ yaala dɔɔni-dɔɔni. [en: Cool earth and indigo dye scent the sunken passages beneath Bamako. A Seal-Keeper lantern sweeps slowly down the corridor.]

Dibi-yɔrɔw bɛ kɔgɔ la: i bɛ se ka i dogo yen sani i ka tɛmɛ ka taa Bùlon Fɔlɔ la. [en: Recessed shadow alcoves line the banco wall: hide there until the sentry passes before slipping to the First Bùlon Gate.]

- [Dogo dibi-yɔrɔ kɔnɔ (Hide in Shadow Alcove)] -> sentry_vault | @ni: notFlag(hidden) | @kɛ: setFlag(hidden, true); log(I bɛ i dogo banco dibi kɔnɔ. Kɔlɔsilikɛla fitinɛ bɛ tɛmɛ i kɔfɛ.)
- [Tɛmɛ kɔlɔsilikɛla kɔfɛ ka taa Bùlon Fɔlɔ la] -> first_bulon | @ni: hasFlag(hidden) | @kɛ: setFlag(hidden, false); log(I bɛ tɛmɛ dɔɔni-dɔɔni ka se Bùlon Fɔlɔ da la.)
- [Boli joona fitinɛ ɲɛfɛ (Dash past lantern — Risky!)] -> sentry_caught | @ni: notFlag(hidden) | @kɛ: addStat(dusu, -25); log(Kɔlɔsilikɛla fitinɛ ye i ye! Dusu -25%.)

## YƆRƆ sentry_caught: Fitinɛ Ye I Ye! (Spotted — Sundial Rewind)
@sigiyɔrɔ: Niaréla Vault
@mɔgɔ: sentry
@kɔlɔ: #8C3F27, #161A31, #D99B32
@sebeni: segin = segin (return / rewind)

Kɔlɔsilikɛla fitinɛ bɛ i minɛ! I ka dusu bɛ dɔgɔya. I bɛ se ka Tile-Kɔlɔsi Segin (Sundial Rewind) baara walima ka segin dibi-yɔrɔ la. [en: A Seal-Keeper lantern sweeps across you! Use Sundial Rewind or step back to the corridor shadows and hide before crossing.]

- [Segin kɔfɛ dugukolo sira la (Step back to corridor)] -> sentry_vault | @kɛ: setFlag(hidden, false); log(I bɛ segin kɔfɛ ka labɛn kura kɛ.)

## YƆRƆ first_bulon: Bùlon Fɔlɔ Da (First Bùlon Call-and-Answer Gate)
@sigiyɔrɔ: Niaréla
@mɔgɔ: gate_keeper
@kan: audio/bam/djelia_ch1_03_prompt.ogg
@kɔlɔ: #1F2A5C, #B9801F, #B98D52
@sebeni: Nba = nba (respectful reply)
@sebeni: kuma = kuma (word / testimony)

Bògòlanfini da belebele bɛ kɔrɔn sira tugu. Bùlon da-kɔlɔsilikɛla bɛ i wele Bamanankan na kɔgɔ kɔfɛ. [en: A carved ochre bògòlanfini gate bars the eastern passage. Behind the lattice, the Bùlon Gate-Keeper calls out in Bamanankan.]

### DA bam-ch1-03-blon-gate: Bùlon Fɔlɔ — Fɔli ni Jaabi (Call & Answer)
@mechanic: call-and-answer
@prompt: I ni sɔgɔma! Jɔn bɛ bùlon da la?
@kan: audio/bam/djelia_ch1_03_prompt.ogg
@success: cistern_bridge
- ok: Nba! Nsan bɛ yan — Màma Kɔrɔ ka kuma bɛ n bolo. | @kan: audio/bam/djelia_ch1_03_ans_ok.ogg | @fb: The heavy banco bar lifts; the Knotted Memory-Cord awakens! | @kɛ: setFlag(gate_open, true); setFlag(cord_unlocked, true); knot(bam-ch1-03-blon-gate); addStat(knots, 1); addStat(dusu, 15)
- err: Ayi, kaba kelen dɔrɔn. | @kan: audio/bam/djelia_ch1_03_ans_w1.ogg | @fb: The keeper chuckles behind the lattice — a pebble rolls out instead of the bolt. | @kɛ: addStat(dusu, -10)
- err: Sɛrɛ ka sira bɛ tugu. | @kan: audio/bam/djelia_ch1_03_ans_w2.ogg | @fb: The shutter slams briefly — invoking Sɛrɛ's seal tightens the bar. | @kɛ: addStat(dusu, -10)

## YƆRƆ cistern_bridge: Joliba Ji-Dinga ni Kabaw Sɛnɛ (Joliba Cistern & Plural Bridge)
@sigiyɔrɔ: Bozola & Joliba
@mɔgɔ: kono
@kan: audio/bam/djelia_ch1_04_kabaw.ogg
@kɔlɔ: #3F7A5A, #1F2A5C, #B9801F
@sebeni: kaba = kaba (stone)
@sebeni: kabaw = kaba + -w (stone + PL)

Joliba ji bɛɛ bɛɛ bɛ tɛmɛ dugukolo dinga kɔnɔ. Kaba kelen dɔrɔn bɛ ji kan, Kɔnɔ bɛ toron jiri kan sanfɛ. [en: Emerald Niger water gleams across a flooded culvert. A single stepping stone (kaba) sits short of the far ledge while Kɔnɔ perches overhead.]

### DA bam-ch1-04-plural-bridge: Kabaw Sɛnɛ — Plural Bridge (-w)
@mechanic: plural-bridge
@prompt: kaba → kabaw (Attach the Bambara plural suffix -w to multiply the stepping stone across the cistern)
@kan: audio/bam/djelia_ch1_04_kabaw.ogg
@success: gates_of_parts
- ok: kaba + -w → kabaw | @kan: audio/bam/djelia_ch1_04_kabaw.ogg | @fb: « kaba → kabaw! » Plural ochre stepping slabs rise across the emerald Joliba cistern. | @kɛ: setFlag(bridge_active, true); knot(bam-ch1-04-plural-bridge); addStat(knots, 1); addStat(dusu, 15)
- err: kaba kelen (singular stone) | @kan: audio/bam/djelia_ch1_03_ans_w1.ogg | @fb: One stone is too short to cross — invoke the plural suffix -w! | @kɛ: addStat(dusu, -10)

## YƆRƆ gates_of_parts: Grand Marché — Kuma-Yɔrɔw Da (Gates of Parts)
@sigiyɔrɔ: Grand Marché
@mɔgɔ: nsan
@kan: audio/bam/djelia_ch2_01_parts.ogg
@kɔlɔ: #B9801F, #8C3F27, #1F2A5C
@sebeni: kárato = kára + -tɔ (reckless + ST)
@sebeni: kárabali = kára + -bali (root + PRIV)

Grand Marché yelen bɛ jigin sanfɛ ka da kaba sɛbɛnnenw kan. Dusu bɛ i kɔnɔ da kɔfɛ. [en: Ochre bazaar light spills down a sky-well onto carved Sebeni morpheme stones. Beyond the arch awaits Dusu.]

### DA bam-ch2-01-gates-of-parts: Grand Marché — Gates of Parts (-tɔ)
@mechanic: gates-of-parts
@prompt: kára + -tɔ → kárato (Slot the stative suffix -tɔ onto the daredevil root to open the Marché arch)
@kan: audio/bam/djelia_ch2_01_parts.ogg
@success: dusu_duel
- ok: kára + -tɔ (stative → kárato) | @kan: audio/bam/djelia_ch2_01_ok.ogg | @fb: Bògòlanfini relief ignites in ochre — the Grand Marché vault opens! | @kɛ: setFlag(parts_open, true); knot(bam-ch2-01-gates-of-parts); addStat(dusu, 15)
- err: kára + -bali (privative → without) | @kan: audio/bam/djelia_ch2_01_w1.ogg | @fb: Privative -bali locks the stone tight — try the stative suffix -tɔ. | @kɛ: addStat(dusu, -10)

## YƆRƆ dusu_duel: Dusu ka Ntalen-Kɛlɛ (Grand Marché Proverbial Duel)
@sigiyɔrɔ: Grand Marché
@mɔgɔ: dusu
@kan: audio/bam/djelia_ch2_02_duel.ogg
@kɔlɔ: #8C3F27, #B9801F, #19224D
@sebeni: dusu = dùsu (heart / courage)
@sebeni: kɛ́nɛ kàn = kɛ́nɛ + kàn (openly / in public)

« Kuma bɛ taa, nka kuma-kɔrɔ bɛ to kɛ́nɛ kàn. » Dusu bɛ jɔ i ɲɛfɛ ni a ka dulɔki bilenman ye. [en: "Words pass, yet the Elder Testimony endures in the open square." Dusu stands before you in a red-laterite tunic, ready for a 3-beat Proverbial Duel.]

### KƐLƐ bam-ch2-02-proverbial-duel: Dusu ka Ntalen-Kɛlɛ (3-Beat Proverbial Duel)
@opponent: dusu
@kan: audio/bam/djelia_ch2_02_duel.ogg
@victory: great_kene_victory
@kɛ: setFlag(duel_won, true); knot(bam-ch2-02-proverbial-duel); addStat(knots, 1); setStat(dusu, 100)
@round: Dusu: « Kárato! I bɛ teliya, nka i tɛ kuma mɛn! » | @kan: audio/bam/djelia_duel_r1.ogg
- ok: N bɛ teliya, nka Màma Kɔrɔ ka kuma bɛ n dusu la. | @fb: Clean counter! Dusu steps back in respect.
- err: Kaba kelen tɛ jɔ. | @fb: Dusu catches the slip — steady your breath and answer with Màma Kɔrɔ's word.
- err: Sɛrɛ ka sira ka di. | @fb: Praising Sɛrɛ's sealed road weakens your stance — answer cleanly.
@round: Dusu: « Bùlon tugu la! Jɔn bɛna sira da yɛlɛ? » | @kan: audio/bam/djelia_duel_r2.ogg
- ok: Kuma-kɔrɔ bɛ bùlon yɛlɛ, kɛ́nɛ kàn! | @fb: Your voice rings across the vault — Dusu nods sharply.
- err: Ayi, an bɛ segin kɔfɛ. | @fb: Retreating surrenders the Testimony — hold your ground.
- err: Kɔnɔ tɛ pan. | @fb: Kɔnɔ flutters overhead in protest — speak of Kuma-kɔrɔ!
@round: Dusu: « Nba, Nsan... an bɛ taa ɲɔgɔn fɛ? » | @kan: audio/bam/djelia_duel_r3.ogg
- ok: Awɔ! An bɛ taa ɲɔgɔn fɛ fo Great Kɛ́nɛ! | @fb: Alliance forged! Dusu steps beside you for the Dusk Assembly.
- err: N kelen bɛ taa. | @fb: Going alone leaves the guilds divided — invite Dusu along.
- err: Taa kɔfɛ! | @fb: Pushing Dusu away breaks the charter's spirit — answer in fellowship.

## YƆRƆ great_kene_victory: Kɛ́nɛ Ba — Kuma-Kɔrɔ Sebagiya (The Great Kɛ́nɛ Dusk Triumph)
@sigiyɔrɔ: Great Kɛ́nɛ
@mɔgɔ: mama_koro
@kan: audio/bam/djelia_ch2_02_duel.ogg
@kɔlɔ: #19224D, #B9801F, #F4F2EC
@sebeni: kɛ́nɛ = kɛ́nɛ (clarity / open square)
@ending: true

Kuma-Kɔrɔ juru kɔnɔna naani bɛɛ bɛ mɛnɛ wula fɛ Kɛ́nɛ Ba kɔnɔ! Nsan ani Dusu bɛ Màma Kɔrɔ ka kuma fɔ kɛ́nɛ kàn, ka Sɛrɛ ka tugu-sɛbɛn tiɲɛ. [en: All 4 Testimony Knots glow at twilight in the Great Kɛ́nɛ! Nsan and Dusu deliver Màma Kɔrɔ's living charter openly, breaking Sɛrɛ's silent decree.]

I bɛ se ka Kuma-Kɔrɔ Juru (Knotted Memory-Cord) dayɛlɛ walasa ka Bamanankan kuma bɛɛ lajɛ, walima ka MALI13 kan wɛrɛw fo. [en: Open the Knotted Memory-Cord to review every Sebeni morpheme, or step into the MALI13 Polyglot Courtyard to greet sister Malian languages.]

- [Foli kɛ MALI13 tɔnw ye (Visit MALI13 Polyglot Courtyard: ful & ses)] -> mali13_courtyard | @kɛ: setFlag(polyglot_visited, true); log(MALI13 kanw bɛ ɲɔgɔn fo Kɛ́nɛ Ba kɔnɔ!)

## YƆRƆ mali13_courtyard: MALI13 Kanw Kɛ́nɛ (MALI13 Polyglot Courtyard)
@sigiyɔrɔ: Great Kɛ́nɛ
@mɔgɔ: nsan
@kɔlɔ: #1F2A5C, #3F7A5A, #B9801F
@sebeni: Jam waali (ful) = jam + waali (peace + spend-night)
@sebeni: Mate ni kani (ses) = mate + ni + kani (how + 2SG + sleep)
@ending: true

Bamanankan (bam): « I ni sɔgɔma! » — Fulfulde Maasina (ful): « Jam waali! Jam tan! » — Koyraboro Senni (ses): « Mate ni kani? Baani sami! » [en: One lightweight engine, thirteen Malian languages: register any MALI13 language pack in PluginRegistry without touching the core runtime.]

- [Segin Kɛ́nɛ Ba la (Return to Great Kɛ́nɛ)] -> great_kene_victory | @kɛ: log(I bɛ segin Kɛ́nɛ Ba la.)
