// Adresse et cle de l'API : le seul fichier qui change selon l'endroit ou tourne l'application.
//   navigateur du poste (npm run web)   : http://localhost:8200  (port 8200 sur ce poste)
//   emulateur Android                   : http://10.0.2.2:8200
//   telephone sur le meme wifi          : http://IP_DU_POSTE:8200
//   (ou sans modifier ce fichier : $env:EXPO_PUBLIC_API_URL='http://IP_DU_POSTE:8201' avant npx expo start)
export const API = { url: process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8200', cle: 'cle-app-mobile-tp11' };
