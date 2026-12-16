export interface QuickPrompt {
  id: string;
  category: string;
  label: string;
  prompt: string;
}

export const QUICK_PROMPTS: QuickPrompt[] = [
  {
    id: "verifikasi-tak",
    category: "Verifikasi TAK",
    label: "Status Verifikasi TAK",
    prompt: "Bagaimana cara cek status verifikasi pengajuan TAK saya?",
  },
  {
    id: "syarat-skpi",
    category: "SKPI",
    label: "Syarat SKPI & Poin Minimal",
    prompt: "Apa syarat pengajuan SKPI dan berapa minimal poin TAK?",
  },
  {
    id: "revisi-tak",
    category: "Perlu Revisi",
    label: "Pengajuan TAK Ditolak",
    prompt: "Pengajuan TAK saya perlu revisi atau ditolak, harus bagaimana?",
  },
  {
    id: "error-sistem",
    category: "Eror Sistem",
    label: "Kendala Eror SITU TAK",
    prompt: "Kenapa terjadi error sistem saat mengakses SITU TAK?",
  },
  {
    id: "tak-kolektif",
    category: "TAK Kolektif LMS",
    label: "TAK Kolektif dari LMS",
    prompt: "Kapan TAK kolektif dari LMS masuk ke sistem?",
  },
];
