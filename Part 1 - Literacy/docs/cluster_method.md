# Caste/ethnic cluster method

How the 142 caste/ethnic groups in Census 2021 (plus "Others, Foreigners & Not Stated") are grouped into 11 clusters. The mapping lives in `data/processed/caste_cluster_lookup.csv`; every row has a `review_note` explaining its assignment.

Source data: National Population and Housing Census 2021, NSO — caste Table 34, *Literacy status by caste and sex* (`data/raw/Indv76_LiteracyStatusByCaste.xlsx`). Group names in the lookup match the census spelling exactly.

## The 11 clusters

Groups listed largest first (population aged 5+).

| Cluster | Groups | Members |
|---|---|---|
| Hill Brahmin | 1 | Brahman - Hill |
| Hill Chhetri | 3 | Kshetri, Thakuri, Sanyasi/Dasnami |
| Madhesi Brahmin/Rajput | 4 | Brahman - Tarai, Rajput, Kayastha, Bhumihar |
| Madhesi other castes | 36 | Yadav, Teli, Koiri/Kushwaha, Kurmi, Dhanuk, Mallaha, Kewat, Kanu, Kalwar, Hajam/Thakur, Sundi, Nuniya, Lohar, Kumhar, Bin, Sonar, Haluwai, Baraee, Kahar, Baniyan, Kathabaniyan, Badhaee/Badhee, Amat, Lodh, Gaderi/Bhediyar, Rajbhar, Rauniyar, Khawas, Mali, Rajdhob, Kewarat, Dev, Chai/Khulaut, Patharkatt/ Kushwadiya, Beldar, Kamar |
| Hill Dalit | 5 | Bishwokarma, Pariyar, Mijar, Badi, Gaine |
| Madhesi Dalit | 17 | Chamar/Harijan/Ram, Musahar, Dusadh/Pasawan/Pasi, Tatma/Tatwa, Khatwe, Dhobi, Bantar/Sardar, Kori, Dom, Khatik, Sarbaria, Dhankar/ Dharikar, Halkhor, Natuwa, Dhandi, Chidimar, Kalar |
| Newar | 1 | Newa (Newar) |
| Mountain/Hill Janajati | 53 | Magar, Tamang, Rai, Gurung, Yakthung/Limbu, Sherpa, Kumal, Gharti/Bhujel, Majhi, Danuwar, Chepang/Praja, Sunuwar, Ghale, Kulung, Thami, Yakkha, Bhote, Bantawa, Pahari, Chamling, Chhantyal/Chhantel, Thakali, Pun, Hyolmo/Yholmopa, Yamphu, Baram / Baramu, Nachhiring, Bahing, Thulung, Jirel, Dolpo, Khaling, Aathpahariya, Mewahang, Dura, Byasi/Sauka, Sampang, Chumba/Nubri, Lepcha, Hayu, Loharung, Mugal/Mugum, Karmarong, Lhopa, Phree, Topkegola, Raute, Walung, Lhomi, Surel, Kusunda, Bankariya, Nurang |
| Tarai Janajati | 16 | Tharu, Rajbansi, Ranatharu, Santhal, Oraon/Kudukh, Gangai, Dhimal, Tajpuriya, Darai, Gondh/Gond, Bote, Meche, Raji, Munda, Kisan, Koche |
| Muslim | 2 | Musalman, Dhunia |
| Others | 5 | Others, Foreigners & Not Stated, Marwadi, Bangali, Done, Punjabi/Sikh |

Newar is a single census group, so it cannot be split further (for example, Newar Dalits are inside it).

## Sources for each decision

1. **Initial mapping.** Every group was first assigned using standard Nepali caste/ethnicity groupings. 32 less certain assignments were flagged `needs_review` and reviewed one by one (2026-12-14). No group is still flagged.
2. **Dalit groups — National Dalit Commission (NDC) 2014 list.** Groups on the NDC list are placed in Hill Dalit or Madhesi Dalit. On review, Dhandi was moved to Madhesi Dalit (on the NDC list) and Done was moved to Others (not on the NDC list, origin unclear). Dhankar/Dharikar and Natuwa were kept in Madhesi Dalit.
3. **Inner Terai groups — majority-belt rule.** For Kumal, Majhi, Danuwar, Darai, Bote and Raji, each group's population aged 5+ was split by ecological belt using the district rows of caste Table 34 and the belts in `district_lookup.csv`. Rule: more than 50% living in Terai districts → Tarai Janajati; otherwise → Mountain/Hill Janajati. Lohar was checked the same way (more than 50% in Madhesh/Terai → Madhesi other castes; mostly Hill → Hill Dalit).
4. **Reviewed and kept.** Thakuri and Sanyasi/Dasnami stay in Hill Chhetri; Ranatharu and Gondh/Gond in Tarai Janajati; Kayastha and Bhumihar in Madhesi Brahmin/Rajput; Dhunia in Muslim; Marwadi, Bangali and Punjabi/Sikh in Others; nine smaller Tarai castes in Madhesi other castes. Phree and Nurang stay in Mountain/Hill Janajati but are unverified tiny groups (840 and 35 people aged 5+).

### Majority-belt results

Shares of each group's population aged 5+ living in district rows of each belt.

| Group | Mountain | Hill | Terai | Cluster |
|---|---|---|---|---|
| Kumal | 2.1% | 51.5% | 46.4% | Mountain/Hill Janajati |
| Majhi | 7.3% | 42.8% | 49.95% | Mountain/Hill Janajati |
| Danuwar | 4.1% | 48.0% | 47.9% | Mountain/Hill Janajati (moved from Tarai Janajati) |
| Darai | 0.1% | 37.8% | 62.1% | Tarai Janajati |
| Bote | 0.1% | 35.0% | 64.9% | Tarai Janajati (moved from Mountain/Hill Janajati) |
| Raji | 0.0% | 30.3% | 69.7% | Tarai Janajati (moved from Mountain/Hill Janajati) |
| Lohar | 0.0% | 2.2% | 97.8% | Madhesi other castes (65.9% live in Madhesh province) |

District rows cover 98.6–100% of each group's national count; the rest is small counts that NSO folds into "Others, Foreigners & Not Stated" at district level.

Belts follow the official NSO ecological classification: Chitwan, Dang and both Nawalparasi districts are Terai; Udayapur, Makwanpur, Sindhuli and Surkhet are Hill.

## Borderline cases

- **Majhi** is 49.95% Terai, 0.05 points below the cut-off, so it stays in Mountain/Hill Janajati. 3.2% of Majhi live in Udayapur; if Udayapur were counted as Terai, Majhi would cross 50%.
- **Kumal** is 46.4% Terai and 51.5% Hill, a near-even split; it stays in Mountain/Hill Janajati.
- **Danuwar** is close to even (48.0% Hill, 47.9% Terai); 12.6% live in Udayapur.

Changing any of these three would move roughly 75,000–120,000 people between the two Janajati clusters, so cluster results for Mountain/Hill and Tarai Janajati should be read with this in mind.
