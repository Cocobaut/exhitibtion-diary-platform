import { useRef } from 'react';

// Giữ giá trị mới nhất trong ref để effect đọc được mà không phải chạy lại mỗi khi giá trị đổi
// (vd: effect chỉ chạy khi mở modal nhưng cần danh sách sổ tay hiện tại)
export function useLatest(value) {
  const ref = useRef(value);
  ref.current = value;
  return ref;
}
