export const apiError = (error, fallback = 'Unable to save changes') => {
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map(e => e.msg).join('. ');
  return fallback;
};