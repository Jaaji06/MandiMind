// Catalog IDs stay unchanged in forms, API requests and stored results.
const kannada = new Map<string, string>([
  ["Arecanut(Betelnut/Supari)", "ಅಡಿಕೆ"],
  ["Beans", "ಬೀನ್ಸ್"],
  ["Bengal Gram(Gram)(Whole)", "ಕಡಲೆಕಾಳು"],
  ["Cauliflower", "ಹೂಕೋಸು"],
  ["Coconut", "ತೆಂಗಿನಕಾಯಿ"],
  ["Cotton", "ಹತ್ತಿ"],
  ["Dry Chillies", "ಒಣ ಮೆಣಸಿನಕಾಯಿ"],
  ["Garlic", "ಬೆಳ್ಳುಳ್ಳಿ"],
  ["Maize", "ಮೆಕ್ಕೆಜೋಳ"],
  ["Onion", "ಈರುಳ್ಳಿ"],
  ["Potato", "ಆಲೂಗಡ್ಡೆ"],
  ["Sweet Potato", "ಸಿಹಿ ಗೆಣಸು"],
  ["Tomato", "ಟೊಮೇಟೊ"],
  ["Bagalkot", "ಬಾಗಲಕೋಟೆ"],
  ["Belagavi", "ಬೆಳಗಾವಿ"],
  ["Bengaluru", "ಬೆಂಗಳೂರು"],
  ["Bidar", "ಬೀದರ್"],
  ["Chamarajanagar", "ಚಾಮರಾಜನಗರ"],
  ["Chikkaballapur", "ಚಿಕ್ಕಬಳ್ಳಾಪುರ"],
  ["Chitradurga", "ಚಿತ್ರದುರ್ಗ"],
  ["Davanagere", "ದಾವಣಗೆರೆ"],
  ["Gadag", "ಗದಗ"],
  ["Haveri", "ಹಾವೇರಿ"],
  ["Hubballi", "ಹುಬ್ಬಳ್ಳಿ"],
  ["Kolar", "ಕೋಲಾರ"],
  ["Koppal", "ಕೊಪ್ಪಳ"],
  ["Mysuru", "ಮೈಸೂರು"],
  ["Raichur", "ರಾಯಚೂರು"],
  ["Ramanagara", "ರಾಮನಗರ"],
  ["Shivamogga", "ಶಿವಮೊಗ್ಗ"],
  ["Udupi", "ಉಡುಪಿ"],
  ["Vijayanagara", "ವಿಜಯನಗರ"],
  ["Vijayapura", "ವಿಜಯಪುರ"],
]);

export function catalogLabel(t: (en: string, kn: string) => string, id?: string) {
  if (!id) return "";
  return t(id, kannada.get(id) ?? id);
}
