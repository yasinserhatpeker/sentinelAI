import type { SocialProvider } from "../api/auth";
import { defineCopy } from "../i18n";

export const providerNames: Record<SocialProvider, string> = { google: "Google", github: "GitHub" };

/** Why a Google or GitHub sign-in or connection did not finish, in plain words. */
export const socialMessages = defineCopy({
  tr: {
    social_unavailable: "Bu giriş yöntemi şu an kullanılamıyor.",
    social_state_invalid: "Giriş zaman aşımına uğradı ya da yarım kaldı. Lütfen yeniden deneyin.",
    social_token_invalid: "Hesabınız doğrulanamadı. Lütfen yeniden deneyin.",
    social_email_missing: "Bu hesapta doğrulanmış bir e-posta adresi bulunamadı. Adresinizi doğrulayıp yeniden deneyin.",
    social_link_required: "Bu e-posta adresiyle zaten bir hesabınız var. Önce her zamanki yönteminizle giriş yapın, sonra Profil sayfasından bağlayın.",
    social_already_linked: "Bu hesap başka bir kullanıcıya bağlı ya da zaten bir hesap bağladınız.",
    social_last_method: "Bu, tek giriş yönteminiz. Kaldırmadan önce başka bir hesap bağlayın.",
    social_account_disabled: "Bu hesapla giriş yapılamıyor. Proje sahibine sorun.",
    social_provider_error: "Giriş iptal edildi ya da sağlayıcıya ulaşılamadı. Lütfen yeniden deneyin.",
    social_rate_limited: "Çok fazla deneme yapıldı. Bir dakika sonra yeniden deneyin.",
    social_signup_throttled: "Çok fazla hesap oluşturuldu. Bir saat sonra yeniden deneyin.",
    other: "İşlem tamamlanamadı. Lütfen yeniden deneyin.",
  },
  en: {
    social_unavailable: "This way of signing in isn't available right now.",
    social_state_invalid: "The sign-in timed out or didn't finish. Please try again.",
    social_token_invalid: "Your account couldn't be verified. Please try again.",
    social_email_missing: "This account has no verified email address. Verify your address and try again.",
    social_link_required: "You already have an account with this email. Sign in the way you usually do, then connect it on your Profile page.",
    social_already_linked: "This account is connected to another user, or you already connected one.",
    social_last_method: "This is your only way to sign in. Connect another account before removing it.",
    social_account_disabled: "You can't sign in with this account. Ask the project owner.",
    social_provider_error: "The sign-in was cancelled, or the provider couldn't be reached. Please try again.",
    social_rate_limited: "Too many attempts. Try again in a minute.",
    social_signup_throttled: "Too many accounts were created. Try again in an hour.",
    other: "That couldn't be completed. Please try again.",
  },
});

export function socialMessage(code: string): string {
  const copy: Record<string, string> = socialMessages();
  return copy[code] || copy.other!;
}
