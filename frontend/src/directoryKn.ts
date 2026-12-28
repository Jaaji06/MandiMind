type Translate = (en: string, kn: string) => string;
const addresses = new Map<string,string>([
  [
    "APMC Athani, Vijaypur Road, Athani, Belagavi District, Karnataka",
    "ಎಪಿಎಂಸಿ ಅಥಣಿ, ವಿಜಯಪುರ ರಸ್ತೆ, ಅಥಣಿ, ಬೆಳಗಾವಿ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ"
  ],
  [
    "APMC Yard, Bailhongal, Belagavi (Belgaum) district, Karnataka",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಬೈಲಹೊಂಗಲ, ಬೆಳಗಾವಿ (ಬೆಳಗಾವಿ) ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ"
  ],
  [
    "APMC Market Yard, Kangrali Road, Belagavi – 590010",
    "ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ, ಕಂಗ್ರಾಳಿ ರಸ್ತೆ, ಬೆಳಗಾವಿ – 590010"
  ],
  [
    "APMC Gokak, Gokak taluk, Belagavi (Belgaum), Karnataka – 591307",
    "ಎಪಿಎಂಸಿ ಗೋಕಾಕ, ಗೋಕಾಕ ತಾಲ್ಲೂಕು, ಬೆಳಗಾವಿ (ಬೆಳಗಾವಿ), ಕರ್ನಾಟಕ – 591307"
  ],
  [
    "APMC Kudchi, Taluk Raybag, District Belagavi, Karnataka (near Ugar Road / Kudachi)",
    "ಎಪಿಎಂಸಿ ಕುಡಚಿ, ರಾಯಬಾಗ ತಾಲ್ಲೂಕು, ಬೆಳಗಾವಿ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ (ಉಗಾರ ರಸ್ತೆ / ಕುಡಚಿ ಬಳಿ)"
  ],
  [
    "APMC Nandgad, Khanapur Taluk, Belagavi, Karnataka 591120",
    "ಎಪಿಎಂಸಿ ನಂದಗಡ, ಖಾನಾಪುರ ತಾಲ್ಲೂಕು, ಬೆಳಗಾವಿ, ಕರ್ನಾಟಕ 591120"
  ],
  [
    "Akol Road, Near Court, Chikodi Taluk, Nippani, Karnataka 591237",
    "ಅಕೋಲ ರಸ್ತೆ, ನ್ಯಾಯಾಲಯದ ಬಳಿ, ಚಿಕ್ಕೋಡಿ ತಾಲ್ಲೂಕು, ನಿಪ್ಪಾಣಿ, ಕರ್ನಾಟಕ 591237"
  ],
  [
    "Main Market, Badami Road ,Radhapurpeth, Ramdurg, Karnataka 591123",
    "ಮುಖ್ಯ ಮಾರುಕಟ್ಟೆ, ಬಾದಾಮಿ ರಸ್ತೆ ,ರಾಧಾಪುರಪೇಟೆ, ರಾಮದುರ್ಗ, ಕರ್ನಾಟಕ 591123"
  ],
  [
    "APMC Yard , Gokak–Sankeshwar Road, Hukkeri Taluk, Sankeshwar, Karnataka 591313",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ , ಗೋಕಾಕ–ಸಂಕೇಶ್ವರ ರಸ್ತೆ, ಹುಕ್ಕೇರಿ ತಾಲ್ಲೂಕು, ಸಂಕೇಶ್ವರ, ಕರ್ನಾಟಕ 591313"
  ],
  [
    "APMC Yard, State Highway 103 / APMC Road, Savadatti, Karnataka 591126",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ರಾಜ್ಯ ಹೆದ್ದಾರಿ 103 / ಎಪಿಎಂಸಿ ರಸ್ತೆ, ಸವದತ್ತಿ, ಕರ್ನಾಟಕ 591126"
  ],
  [
    "APMC Road / Yaragatti, Savadatti Taluk, Karnataka 591129",
    "ಎಪಿಎಂಸಿ ರಸ್ತೆ / ಯರಗಟ್ಟಿ, ಸವದತ್ತಿ ತಾಲ್ಲೂಕು, ಕರ್ನಾಟಕ 591129"
  ],
  [
    "Agrahara Tank Bund Road, Binnypet, Bengaluru, Karnataka – 560023",
    "ಅಗ್ರಹಾರ ಕೆರೆ ಏರಿ ರಸ್ತೆ, ಬಿನ್ನಿಪೇಟೆ, ಬೆಂಗಳೂರು, ಕರ್ನಾಟಕ – 560023"
  ],
  [
    "APMC Channapatna, B.M. Road, Channapatna, Bengaluru South (Ramanagara) District, Karnataka – 562160",
    "ಎಪಿಎಂಸಿ ಚನ್ನಪಟ್ಟಣ, ಬಿ.ಎಂ. ರಸ್ತೆ, ಚನ್ನಪಟ್ಟಣ, ಬೆಂಗಳೂರು ದಕ್ಷಿಣ (ರಾಮನಗರ) ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 562160"
  ],
  [
    "APMC Doddaballapur, Near TB Circle, Tumkur Road, Doddaballapur, Bengaluru Rural District, Karnataka – 561203",
    "ಎಪಿಎಂಸಿ ದೊಡ್ಡಬಳ್ಳಾಪುರ, ಟಿಬಿ ವೃತ್ತದ ಬಳಿ, ತುಮಕೂರು ರಸ್ತೆ, ದೊಡ್ಡಬಳ್ಳಾಪುರ, ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 561203"
  ],
  [
    "APMC Hoskote, TG Extension, 2nd Cross, PLD Bank, 1st Floor, Hoskote, Bengaluru Rural District, Karnataka – 562114",
    "ಎಪಿಎಂಸಿ ಹೊಸಕೋಟೆ, ಟಿಜಿ ಬಡಾವಣೆ, ೨ನೇ ಅಡ್ಡರಸ್ತೆ, ಪಿಎಲ್‌ಡಿ ಬ್ಯಾಂಕ್, ಮೊದಲ ಮಹಡಿ, ಹೊಸಕೋಟೆ, ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 562114"
  ],
  [
    "APMC Kanakapura, Kanakapura–Bangalore Road / Ramanagara–Kanakapura Bypass Road, Kanakapura, Bengaluru South (Ramanagara) District, Karnataka – 562117",
    "ಎಪಿಎಂಸಿ ಕನಕಪುರ, ಕನಕಪುರ–ಬೆಂಗಳೂರು ರಸ್ತೆ / ರಾಮನಗರ–ಕನಕಪುರ ಬೈಪಾಸ್ ರಸ್ತೆ, ಕನಕಪುರ, ಬೆಂಗಳೂರು ದಕ್ಷಿಣ (ರಾಮನಗರ) ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 562117"
  ],
  [
    "APMC Ramanagara, B.M. Road (State Highway 17), Balageri, Opposite Mini Vidhana Soudha, Ramanagara, Karnataka – 562159",
    "ಎಪಿಎಂಸಿ ರಾಮನಗರ, ಬಿ.ಎಂ. ರಸ್ತೆ (ರಾಜ್ಯ ಹೆದ್ದಾರಿ 17), ಬಾಲಗೇರಿ, ಮಿನಿ ವಿಧಾನಸೌಧದ ಎದುರು, ರಾಮನಗರ, ಕರ್ನಾಟಕ – 562159"
  ],
  [
    "Bengaluru APMC, Mahatma Gandhi (M.G.) Complex, 80 Feet Road, APMC Yard,Bengaluru, Karnataka – 560022",
    "ಬೆಂಗಳೂರು ಎಪಿಎಂಸಿ, ಮಹಾತ್ಮ ಗಾಂಧಿ (ಎಂ.ಜಿ.) ಸಂಕೀರ್ಣ, 80 ಅಡಿ ರಸ್ತೆ, ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ,ಬೆಂಗಳೂರು, ಕರ್ನಾಟಕ – 560022"
  ],
  [
    "Agricultural Produce Market Committee (APMC), APMC Yard, M.G. Road (NH 206 / NH 69), Chikkaballapur, Karnataka – 562101",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಎಂ.ಜಿ. ರಸ್ತೆ (ರಾಷ್ಟ್ರೀಯ ಹೆದ್ದಾರಿ 206 / ರಾಷ್ಟ್ರೀಯ ಹೆದ್ದಾರಿ 69), ಚಿಕ್ಕಬಳ್ಳಾಪುರ, ಕರ್ನಾಟಕ – 562101"
  ],
  [
    "Agricultural Produce Market Committee (APMC), Chelur Road, Chintamani, Chikkaballapur District, Karnataka – 563125",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಚೇಳೂರು ರಸ್ತೆ, ಚಿಂತಾಮಣಿ, ಚಿಕ್ಕಬಳ್ಳಾಪುರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 563125"
  ],
  [
    "Agricultural Produce Market Committee (APMC), B.H. Road (RMC Main Road, Mittenahalli), Gauribidanur, Chikkaballapur District, Karnataka – 561208",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಬಿ.ಎಚ್. ರಸ್ತೆ (ಆರ್‌ಎಂಸಿ ಮುಖ್ಯ ರಸ್ತೆ, ಮಿಟ್ಟೇನಹಳ್ಳಿ), ಗೌರಿಬಿದನೂರು, ಚಿಕ್ಕಬಳ್ಳಾಪುರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 561208"
  ],
  [
    "Agricultural Produce Market Committee (APMC), Bangalore Road (Bellary–Hiriyur Road, Madakari Nagara), Challakere, Chitradurga District, Karnataka – 577522",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಬೆಂಗಳೂರು ರಸ್ತೆ (ಬಳ್ಳಾರಿ–ಹಿರಿಯೂರು ರಸ್ತೆ, ಮದಕರಿ ನಗರ), ಚಳ್ಳಕೆರೆ, ಚಿತ್ರದುರ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 577522"
  ],
  [
    "Agricultural Produce Market Committee (APMC), APMC Yard Main Road, Adarsha Nagar (off P.B. Road), Chitradurga, Karnataka – 577502",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ ಮುಖ್ಯ ರಸ್ತೆ, ಆದರ್ಶ ನಗರ (ಪಿ.ಬಿ. ರಸ್ತೆಯಿಂದ ಒಳಗೆ), ಚಿತ್ರದುರ್ಗ, ಕರ್ನಾಟಕ – 577502"
  ],
  [
    "Agricultural Produce Market Committee (APMC), A.P.M.C Yard, Babbur Farm Road, Hiriyur, Chitradurga District, Karnataka – 577598 / 577599.",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಬಬ್ಬೂರು ಫಾರ್ಮ್ ರಸ್ತೆ, ಹಿರಿಯೂರು, ಚಿತ್ರದುರ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 577598 / 577599."
  ],
  [
    "Agricultural Produce Market Committee (APMC), Shimoga–Chitradurga Road (1st Floor, Above PLD / PAD Bank), Holalkere, Chitradurga District, Karnataka – 577526",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಶಿವಮೊಗ್ಗ–ಚಿತ್ರದುರ್ಗ ರಸ್ತೆ (ಮೊದಲ ಮಹಡಿ, ಪಿಎಲ್‌ಡಿ / ಪಿಎಡಿ ಬ್ಯಾಂಕಿನ ಮೇಲೆ), ಹೊಳಲ್ಕೆರೆ, ಚಿತ್ರದುರ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 577526"
  ],
  [
    "Agricultural Produce Market Committee (APMC), A.P.M.C Yard, Huliyar Road, Hosadurga, Chitradurga District, Karnataka – 577527",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಹುಳಿಯಾರು ರಸ್ತೆ, ಹೊಸದುರ್ಗ, ಚಿತ್ರದುರ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 577527"
  ],
  [
    "A.P.M.C. Yard, B.B. Road (Bellary–Bengaluru Road), Rampura, Molakalmuru Taluk, Chitradurga District, Karnataka 577540",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಬಿ.ಬಿ. ರಸ್ತೆ (ಬಳ್ಳಾರಿ–ಬೆಂಗಳೂರು ರಸ್ತೆ), ರಾಂಪುರ, ಮೊಳಕಾಲ್ಮೂರು ತಾಲ್ಲೂಕು, ಚಿತ್ರದುರ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 577540"
  ],
  [
    "Agricultural Produce Market Committee (APMC), NH 13 (Chikkulikere), Channagiri, Davanagere District, Karnataka – 577213",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ರಾಷ್ಟ್ರೀಯ ಹೆದ್ದಾರಿ 13 (ಚಿಕ್ಕುಲಿಕೆರೆ), ಚನ್ನಗಿರಿ, ದಾವಣಗೆರೆ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 577213"
  ],
  [
    "Agricultural Produce Market Committee (APMC), Near New Bus Stand, Bamboo Road (off P.B. Road), APMC Yard, Davanagere, Karnataka – 577003",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಹೊಸ ಬಸ್ ನಿಲ್ದಾಣದ ಬಳಿ, ಬಿದಿರು ರಸ್ತೆ (ಪಿ.ಬಿ. ರಸ್ತೆಯಿಂದ ಒಳಗೆ), ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ದಾವಣಗೆರೆ, ಕರ್ನಾಟಕ – 577003"
  ],
  [
    "Agricultural Produce Market Committee (APMC), APMC Yard, Kotturu Road, Harapanahalli, Vijayanagara District, Karnataka – 583131",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಕೊಟ್ಟೂರು ರಸ್ತೆ, ಹರಪನಹಳ್ಳಿ, ವಿಜಯನಗರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 583131"
  ],
  [
    "Agricultural Produce Market Committee (APMC), Shivamogga Road (Shimoga Road), Harihara, Davanagere District, Karnataka – 577601",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ಶಿವಮೊಗ್ಗ ರಸ್ತೆ (ಶಿವಮೊಗ್ಗ ರಸ್ತೆ), ಹರಿಹರ, ದಾವಣಗೆರೆ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 577601"
  ],
  [
    "Agricultural Produce Market Committee (APMC), Nyamathi Road, Honnali, Davanagere District, Karnataka – 577217",
    "ಕೃಷಿ ಉತ್ಪನ್ನ ಮಾರುಕಟ್ಟೆ ಸಮಿತಿ (ಎಪಿಎಂಸಿ), ನ್ಯಾಮತಿ ರಸ್ತೆ, ಹೊನ್ನಾಳಿ, ದಾವಣಗೆರೆ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ – 577217"
  ],
  [
    "A.P.M.C. Jagalur, Davanagere Road, Jagalur, Davanagere District, Karnataka 577528.",
    "ಎಪಿಎಂಸಿ ಜಗಳೂರು, ದಾವಣಗೆರೆ ರಸ್ತೆ, ಜಗಳೂರು, ದಾವಣಗೆರೆ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 577528."
  ],
  [
    "APMC Market Yard, APMC Road, Vidya Nagar / Panchakshari Nagar, Gadag-Betageri, Gadag District, Karnataka 582101",
    "ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ, ಎಪಿಎಂಸಿ ರಸ್ತೆ, ವಿದ್ಯಾ ನಗರ / ಪಂಚಾಕ್ಷರಿ ನಗರ, ಗದಗ-ಬೆಟಗೇರಿ, ಗದಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 582101"
  ],
  [
    "A.P.M.C. Yard, Laxmeshwar, Laxmeshwar Taluk, Gadag District, Karnataka 582116.",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಲಕ್ಷ್ಮೇಶ್ವರ, ಲಕ್ಷ್ಮೇಶ್ವರ ತಾಲ್ಲೂಕು, ಗದಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 582116."
  ],
  [
    "A.P.M.C. Market Yard, Opposite New J.M.F.C. Court, Gadag–Mundargi Road, Mundargi, Mundargi Taluk, Gadag District, Karnataka 582118.",
    "ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ, ಹೊಸ ಜೆಎಂಎಫ್‌ಸಿ ನ್ಯಾಯಾಲಯದ ಎದುರು, ಗದಗ–ಮುಂಡರಗಿ ರಸ್ತೆ, ಮುಂಡರಗಿ, ಮುಂಡರಗಿ ತಾಲ್ಲೂಕು, ಗದಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 582118."
  ],
  [
    "A.P.M.C. Market Yard, Behind Post Office, Banahatti Road, Nargund, Gadag District, Karnataka 582207",
    "ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ, ಅಂಚೆ ಕಚೇರಿಯ ಹಿಂದೆ, ಬನಹಟ್ಟಿ ರಸ್ತೆ, ನರಗುಂದ, ಗದಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 582207"
  ],
  [
    "Main Market Holealur, Ron Taluk, Gadag District, Karnataka 582203.",
    "ಮುಖ್ಯ ಮಾರುಕಟ್ಟೆ ಹೊಳೆಆಲೂರು, ರೋಣ ತಾಲ್ಲೂಕು, ಗದಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 582203."
  ],
  [
    "A.P.M.C. Yard, Rattihalli Road, Byadagi, Haveri District, Karnataka 581106.",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ರಟ್ಟಿಹಳ್ಳಿ ರಸ್ತೆ, ಬ್ಯಾಡಗಿ, ಹಾವೇರಿ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 581106."
  ],
  [
    "A.P.M.C. Hangal, Hubli Road (Tadas–Gondi Road), Hangal, Haveri District, Karnataka 581104.",
    "ಎಪಿಎಂಸಿ ಹಾನಗಲ್, ಹುಬ್ಬಳ್ಳಿ ರಸ್ತೆ (ತಡಸ–ಗೊಂಡಿ ರಸ್ತೆ), ಹಾನಗಲ್, ಹಾವೇರಿ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 581104."
  ],
  [
    "A.P.M.C. Haveri, Guttal Road, Aladakatti, Haveri, Haveri District, Karnataka 581110.",
    "ಎಪಿಎಂಸಿ ಹಾವೇರಿ, ಗುತ್ತಲ ರಸ್ತೆ, ಆಲದಕಟ್ಟಿ, ಹಾವೇರಿ, ಹಾವೇರಿ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 581110."
  ],
  [
    "A.P.M.C. Hirekerur, Masur Road, Hirekerur, Haveri District, Karnataka 581111.",
    "ಎಪಿಎಂಸಿ ಹಿರೇಕೆರೂರು, ಮಾಸೂರು ರಸ್ತೆ, ಹಿರೇಕೆರೂರು, ಹಾವೇರಿ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 581111."
  ],
  [
    "A.P.M.C. Yard, Station Road, Vageesh Nagar (Near Ashok Circle), Ranebennur, Haveri District, Karnataka 581115.",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ನಿಲ್ದಾಣ ರಸ್ತೆ, ವಾಗೀಶ ನಗರ (ಅಶೋಕ ವೃತ್ತದ ಬಳಿ), ರಾಣೆಬೆನ್ನೂರು, ಹಾವೇರಿ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 581115."
  ],
  [
    "A.P.M.C. Savanur, Pala–Badami Road (near Bus Stand Road), Savanur, Haveri District, Karnataka 581118.",
    "ಎಪಿಎಂಸಿ ಸವಣೂರು, ಪಾಲಾ–ಬಾದಾಮಿ ರಸ್ತೆ (ಬಸ್ ನಿಲ್ದಾಣ ರಸ್ತೆಯ ಬಳಿ), ಸವಣೂರು, ಹಾವೇರಿ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 581118."
  ],
  [
    "A.P.M.C. Shiggaon, Shiggaon (Shiggavi), Haveri District, Karnataka 581205",
    "ಎಪಿಎಂಸಿ ಶಿಗ್ಗಾಂವಿ, ಶಿಗ್ಗಾಂವಿ (ಶಿಗ್ಗಾವಿ), ಹಾವೇರಿ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 581205"
  ],
  [
    "A.P.M.C. Market Yard, Pune–Bengaluru Road, Amargol, Hubballi, Dharwad District, Karnataka 580025",
    "ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ, ಪುಣೆ–ಬೆಂಗಳೂರು ರಸ್ತೆ, ಅಮರಗೋಳ, ಹುಬ್ಬಳ್ಳಿ, ಧಾರವಾಡ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 580025"
  ],
  [
    "A.P.M.C. Annigeri, Annigeri Taluk, Dharwad District, Karnataka 582201",
    "ಎಪಿಎಂಸಿ ಅಣ್ಣಿಗೇರಿ, ಅಣ್ಣಿಗೇರಿ ತಾಲ್ಲೂಕು, ಧಾರವಾಡ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 582201"
  ],
  [
    "A.P.M.C. Dharwad, Mahantha Swami Market, Savadatti Road (Near Murugamath), Dharwad, Dharwad District, Karnataka 580006",
    "ಎಪಿಎಂಸಿ ಧಾರವಾಡ, ಮಹಾಂತ ಸ್ವಾಮಿ ಮಾರುಕಟ್ಟೆ, ಸವದತ್ತಿ ರಸ್ತೆ (ಮುರುಘಾಮಠದ ಬಳಿ), ಧಾರವಾಡ, ಧಾರವಾಡ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 580006"
  ],
  [
    "A.P.M.C. Kalaghatagi, Hubli–Karwar Road, Madkihonnihalli, Kalaghatagi, Dharwad District, Karnataka 581204",
    "ಎಪಿಎಂಸಿ ಕಲಘಟಗಿ, ಹುಬ್ಬಳ್ಳಿ–ಕಾರವಾರ ರಸ್ತೆ, ಮಡಕಿಹೊನ್ನಿಹಳ್ಳಿ, ಕಲಘಟಗಿ, ಧಾರವಾಡ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 581204"
  ],
  [
    "A.P.M.C. Yard, Kundgol, Dharwad District, Karnataka 581113",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಕುಂದಗೋಳ, ಧಾರವಾಡ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 581113"
  ],
  [
    "A.P.M.C. Yard, Kolar Main Road (near Court), AMPC Colony, Bangarapet, Kolar District, Karnataka 563114",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಕೋಲಾರ ಮುಖ್ಯ ರಸ್ತೆ (ನ್ಯಾಯಾಲಯದ ಬಳಿ), ಎಎಂಪಿಸಿ ಕಾಲೊನಿ, ಬಂಗಾರಪೇಟೆ, ಕೋಲಾರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 563114"
  ],
  [
    "A.P.M.C. Yard, Kolar–Bangalore Bypass Road (near NH 75, Kalavanchi), Kolar, Kolar District, Karnataka 563101",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಕೋಲಾರ–ಬೆಂಗಳೂರು ಬೈಪಾಸ್ ರಸ್ತೆ (ಕಲವಂಚಿ, ರಾಷ್ಟ್ರೀಯ ಹೆದ್ದಾರಿ 75ರ ಬಳಿ), ಕೋಲಾರ, ಕೋಲಾರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 563101"
  ],
  [
    "A.P.M.C. Yard, Malur–Hoskote Road (SH 95), Near Pump House, Malur, Kolar District, Karnataka 563130",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಮಾಲೂರು–ಹೊಸಕೋಟೆ ರಸ್ತೆ (ರಾಜ್ಯ ಹೆದ್ದಾರಿ 95), ಪಂಪ್ ಹೌಸ್ ಬಳಿ, ಮಾಲೂರು, ಕೋಲಾರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 563130"
  ],
  [
    "A.P.M.C. Yard, M.N. Halli Road (Mallanayakanahalli Road), Mulbagal, Kolar District, Karnataka 563131",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಎಂ.ಎನ್. ಹಳ್ಳಿ ರಸ್ತೆ (ಮಲ್ಲನಾಯಕನಹಳ್ಳಿ ರಸ್ತೆ), ಮುಳಬಾಗಿಲು, ಕೋಲಾರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 563131"
  ],
  [
    "A.P.M.C. Yard, Chintamani Road (NH 234), Boyinachanapalli, Indira Nagar, Srinivaspur Taluk, Kolar District, Karnataka 563135",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಚಿಂತಾಮಣಿ ರಸ್ತೆ (ರಾಷ್ಟ್ರೀಯ ಹೆದ್ದಾರಿ 234), ಬೋಯಿನಾಚನಪಲ್ಲಿ, ಇಂದಿರಾ ನಗರ, ಶ್ರೀನಿವಾಸಪುರ ತಾಲ್ಲೂಕು, ಕೋಲಾರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 563135"
  ],
  [
    "A.P.M.C. Yard, Nanjangud Road (Mysuru–Ooty Highway, NH 766, near Southern Outer Ring Road Junction), Bandipalya, Mysuru, Mysuru District, Karnataka 570025",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ನಂಜನಗೂಡು ರಸ್ತೆ (ಮೈಸೂರು–ಊಟಿ ಹೆದ್ದಾರಿ, ರಾಷ್ಟ್ರೀಯ ಹೆದ್ದಾರಿ 766, ದಕ್ಷಿಣ ಹೊರವರ್ತುಲ ರಸ್ತೆ ಜಂಕ್ಷನ್ ಬಳಿ), ಬಂಡಿಪಾಳ್ಯ, ಮೈಸೂರು, ಮೈಸೂರು ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 570025"
  ],
  [
    "A.P.M.C. Market Yard, B.M. Road (Bengaluru–Mangaluru Highway), Razakh Nagar, Hunsur, Mysuru District, Karnataka 571105",
    "ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ, ಬಿ.ಎಂ. ರಸ್ತೆ (ಬೆಂಗಳೂರು–ಮಂಗಳೂರು ಹೆದ್ದಾರಿ), ರಜಾಕ್ ನಗರ, ಹುಣಸೂರು, ಮೈಸೂರು ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 571105"
  ],
  [
    "A.P.M.C. Yard, Mysuru–Hassan Road (SH 117), Krishnarajanagara (K.R. Nagar), Mysuru District, Karnataka 571602",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಮೈಸೂರು–ಹಾಸನ ರಸ್ತೆ (ರಾಜ್ಯ ಹೆದ್ದಾರಿ 117), ಕೃಷ್ಣರಾಜನಗರ (ಕೆ.ಆರ್. ನಗರ), ಮೈಸೂರು ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 571602"
  ],
  [
    "A.P.M.C. Yard, Hullahalli Road / Mysuru–Nanjangud Road, Kempe Gowda Layout, Nanjangud, Mysuru District, Karnataka 571301",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಹುಲ್ಲಹಳ್ಳಿ ರಸ್ತೆ / ಮೈಸೂರು–ನಂಜನಗೂಡು ರಸ್ತೆ, ಕೆಂಪೇ ಗೌಡ ಬಡಾವಣೆ, ನಂಜನಗೂಡು, ಮೈಸೂರು ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 571301"
  ],
  [
    "A.P.M.C. Yard, Siddapura Road, Periyapatna (Piriyapattana), Mysuru District, Karnataka 571107.",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಸಿದ್ದಾಪುರ ರಸ್ತೆ, ಪಿರಿಯಾಪಟ್ಟಣ (ಪಿರಿಯಾಪಟ್ಟಣ), ಮೈಸೂರು ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 571107."
  ],
  [
    "A.P.M.C. Yard, Santhesaragur, Saragur Taluk (formerly H.D. Kote Taluk), Mysuru District, Karnataka 571121",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಸಂತೆಸರಗೂರು, ಸರಗೂರು ತಾಲ್ಲೂಕು (ಹಿಂದೆ ಎಚ್.ಡಿ. ಕೋಟೆ ತಾಲ್ಲೂಕು), ಮೈಸೂರು ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 571121"
  ],
  [
    "A.P.M.C. Yard, Nanjangud Road (SH 84), Helavarahundi, Tirumakudalu Narasipura (T. Narasipura), Mysuru District, Karnataka 571124",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ನಂಜನಗೂಡು ರಸ್ತೆ (ರಾಜ್ಯ ಹೆದ್ದಾರಿ 84), ಹೆಳವರಹುಂಡಿ, ತಿರುಮಕೂಡಲು ನರಸೀಪುರ (ಟಿ. ನರಸೀಪುರ), ಮೈಸೂರು ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 571124"
  ],
  [
    "A.P.M.C. Yard, C.N. Road (Channagiri–Narasimharajapura Road / Indira Nagar), Bhadravathi, Shivamogga District, Karnataka 577301",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಸಿ.ಎನ್. ರಸ್ತೆ (ಚನ್ನಗಿರಿ–ನರಸಿಂಹರಾಜಪುರ ರಸ್ತೆ / ಇಂದಿರಾ ನಗರ), ಭದ್ರಾವತಿ, ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 577301"
  ],
  [
    "Hosanagar Main Market Yard, Nehru Road, Hosanagara, Shivamogga District, Karnataka 577418.",
    "ಹೊಸನಗರ ಮುಖ್ಯ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ, ನೆಹರು ರಸ್ತೆ, ಹೊಸನಗರ, ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 577418."
  ],
  [
    "A.P.M.C. Yard, Elli Road (Yeli Road), Bhimaneri, Sagara, Shivamogga District, Karnataka 577401.",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಎಲ್ಲಿ ರಸ್ತೆ (ಯೇಲಿ ರಸ್ತೆ), ಭೀಮನೇರಿ, ಸಾಗರ, ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 577401."
  ],
  [
    "A.P.M.C. Yard, S.S. Road (Shimoga–Shiralakoppa Road), Shikaripura, Shivamogga District, Karnataka 577427",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಎಸ್.ಎಸ್. ರಸ್ತೆ (ಶಿವಮೊಗ್ಗ–ಶಿರಾಳಕೊಪ್ಪ ರಸ್ತೆ), ಶಿಕಾರಿಪುರ, ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 577427"
  ],
  [
    "A.P.M.C. Yard, Sagara Road (NH 69), Vinoba Nagara, Shivamogga, Shivamogga District, Karnataka 577204.",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಸಾಗರ ರಸ್ತೆ (ರಾಷ್ಟ್ರೀಯ ಹೆದ್ದಾರಿ 69), ವಿನೋಬಾ ನಗರ, ಶಿವಮೊಗ್ಗ, ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 577204."
  ],
  [
    "A.P.M.C. Main Market Yard, Sagara–Soraba Road, Soraba, Soraba Taluk, Shivamogga District, Karnataka 577429.",
    "ಎಪಿಎಂಸಿ ಮುಖ್ಯ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ, ಸಾಗರ–ಸೊರಬ ರಸ್ತೆ, ಸೊರಬ, ಸೊರಬ ತಾಲ್ಲೂಕು, ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 577429."
  ],
  [
    "A.P.M.C. Yard, Agumbe–Thirthahalli Road (SH 1, opposite Madhan Canteen), Thirthahalli, Shivamogga District, Karnataka 577432.",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಆಗುಂಬೆ–ತೀರ್ಥಹಳ್ಳಿ ರಸ್ತೆ (ರಾಜ್ಯ ಹೆದ್ದಾರಿ 1, ಮದನ್ ಕ್ಯಾಂಟೀನ್ ಎದುರು), ತೀರ್ಥಹಳ್ಳಿ, ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 577432."
  ],
  [
    "A.P.M.C. Yard, Near Bus Stand, Agharkhed Road, Indi, Vijayapura District, Karnataka 586209 (alternate directory PIN: 586211)",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಬಸ್ ನಿಲ್ದಾಣದ ಬಳಿ, ಅಗರಖೇಡ ರಸ್ತೆ, ಇಂಡಿ, ವಿಜಯಪುರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 586209 (ಪರ್ಯಾಯ ಅಂಚೆ ಸಂಕೇತ: 586211)"
  ],
  [
    "A.P.M.C. Yard, Golgeri Road (SH 16), Sindagi, Sindagi Taluk, Vijayapura District, Karnataka 586128",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಗೋಲಗೇರಿ ರಸ್ತೆ (ರಾಜ್ಯ ಹೆದ್ದಾರಿ 16), ಸಿಂದಗಿ, ಸಿಂದಗಿ ತಾಲ್ಲೂಕು, ವಿಜಯಪುರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 586128"
  ],
  [
    "A.P.M.C. Yard, Near Bus Stand, Talikoti (Talikote), Vijayapura District, Karnataka 586214.",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ಬಸ್ ನಿಲ್ದಾಣದ ಬಳಿ, ತಾಳಿಕೋಟೆ (ತಾಳಿಕೋಟೆ), ವಿಜಯಪುರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 586214."
  ],
  [
    "A.P.M.C. Yard, Neelakanteshwara Market Yard, Indi Road (Atal Bihari Vajpayee Marg), Vijayapura, Vijayapura District, Karnataka 586101",
    "ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ, ನೀಲಕಂಠೇಶ್ವರ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ, ಇಂಡಿ ರಸ್ತೆ (ಅಟಲ್ ಬಿಹಾರಿ ವಾಜಪೇಯಿ ಮಾರ್ಗ), ವಿಜಯಪುರ, ವಿಜಯಪುರ ಜಿಲ್ಲೆ, ಕರ್ನಾಟಕ 586101"
  ]
]);
export function localAddress(t: Translate, address = "") {
  return t(address, addresses.get(address.trim()) ?? address);
}
export function localHours(t: Translate, hours: string) {
  const time = (h: string, m: string, period: string) =>
    String(Number(h) % 12 + (period === "PM" ? 12 : 0)).padStart(2, "0") + ":" + m;
  return t(hours, hours.replace(/(\d+):(\d+) (AM|PM)/g, (_,h,m,p) => time(h,m,p)).replace(" to ", " ರಿಂದ ") + " ರವರೆಗೆ");
}
