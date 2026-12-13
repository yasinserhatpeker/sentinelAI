import { defineCopy } from "./index";

/** Dashboard section names, shared by the side menu, the page title and the tour. */
export const navLabels = defineCopy({
  tr: { home: "Başlarken", overview: "Genel durum", service: "Servisler", incidents: "Olaylar", experiments: "Deneyler", setup: "Kurulum", team: "Ekip", history: "Değişiklik geçmişi", notifications: "Bildirimler", settings: "Ayarlar", profile: "Profil" },
  en: { home: "Get started", overview: "Overview", service: "Services", incidents: "Incidents", experiments: "Experiments", setup: "Setup", team: "Team", history: "Change history", notifications: "Notifications", settings: "Settings", profile: "Profile" },
});

export type NavKey = keyof ReturnType<typeof navLabels>;
