// Tách khỏi file Provider để Fast Refresh của Vite chỉ thấy component trong file .jsx
import { createContext, useContext, useState, useEffect } from 'react';

export const LanguageContext = createContext(null);

/**
 * Helper trích xuất nội dung đa ngôn ngữ cho nội dung do ban quản trị soạn (hòm thư, capsule).
 * Nội dung người dùng tự viết dùng getOriginalText để luôn giữ nguyên lời gốc.
 * - Nếu tiếng Anh (en): tải cột _en tương ứng (ví dụ: title_en, content_en, short_content_en, message_en).
 * - Nếu tiếng Việt (vi): tải cột _vi tương ứng (ví dụ: title_vi, content_vi, short_content_vi, message_vi).
 * - Tự động fallback linh hoạt nếu một trong 2 cột để trống.
 */
export function getLocalizedText(item, field, currentLang = 'vi') {
  if (!item) return '';
  if (typeof item === 'string') return item;

  const targetLang = currentLang === 'en' ? 'en' : 'vi';
  const fallbackLang = targetLang === 'en' ? 'vi' : 'en';

  const targetCol = `${field}_${targetLang}`;
  const fallbackCol = `${field}_${fallbackLang}`;

  // 1. Cột đúng ngôn ngữ yêu cầu
  if (item[targetCol] && typeof item[targetCol] === 'string' && item[targetCol].trim().length > 0) {
    return item[targetCol];
  }

  // 2. Cột ngôn ngữ gốc hoặc không có hậu tố (ví dụ: item.title, item.content, item.message)
  if (item[field] && typeof item[field] === 'string' && item[field].trim().length > 0) {
    return item[field];
  }

  // 3. Cột ngôn ngữ thay thế
  if (item[fallbackCol] && typeof item[fallbackCol] === 'string' && item[fallbackCol].trim().length > 0) {
    return item[fallbackCol];
  }

  return '';
}

const hasText = (v) => typeof v === 'string' && v.trim().length > 0;

/**
 * Lời gốc của tác giả. Cột không hậu tố (title, content...) luôn lưu bản gốc,
 * hai cột _vi/_en chỉ dùng làm dự phòng cho dữ liệu cũ.
 */
export function getOriginalText(item, field) {
  if (!item) return '';
  if (typeof item === 'string') return item;
  if (hasText(item[field])) return item[field];
  if (hasText(item[`${field}_vi`])) return item[`${field}_vi`];
  if (hasText(item[`${field}_en`])) return item[`${field}_en`];
  return '';
}

/**
 * Bản dịch sang ngôn ngữ giao diện, nếu admin đã thêm và khác với bản gốc; ngược lại trả ''.
 */
export function getTranslatedText(item, field, currentLang = 'vi') {
  if (!item || typeof item === 'string') return '';
  const translated = item[`${field}_${currentLang === 'en' ? 'en' : 'vi'}`];
  if (!hasText(translated)) return '';
  return translated.trim() === getOriginalText(item, field).trim() ? '' : translated;
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error('useLanguage must be used within a LanguageProvider');
  }
  return context;
}

/**
 * Bật/tắt xem bản dịch cho một nội dung người dùng.
 * Chỉ có bản dịch khi admin đã dịch sang đúng ngôn ngữ giao diện đang chọn.
 */
export function useTranslationToggle(item, fields) {
  const { language } = useLanguage();
  const [showTranslation, setShowTranslation] = useState(false);
  const itemId = item?.id;

  useEffect(() => {
    setShowTranslation(false);
  }, [itemId]);

  const hasTranslation = fields.some((f) => getTranslatedText(item, f, language));

  const text = (field) => {
    const translated = showTranslation ? getTranslatedText(item, field, language) : '';
    return translated || getOriginalText(item, field);
  };

  return {
    hasTranslation,
    showTranslation: hasTranslation && showTranslation,
    toggleTranslation: () => setShowTranslation((v) => !v),
    text,
  };
}
