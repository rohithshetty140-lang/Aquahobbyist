import { useNavigate } from 'react-router-dom';
import CommonHeader from '@/components/CommonHeader';
import { BriefcaseBusiness, Settings, ChevronRight } from 'lucide-react';
export default function OwnerMorePage() {
  const navigate = useNavigate();
  return <main className="min-h-screen bg-slate-50" data-testid="owner-more-page"><CommonHeader title="More" showBack /><div className="max-w-4xl mx-auto p-5 sm:p-8 space-y-6"><h1 className="font-heading text-2xl font-bold">More</h1><div className="divide-y border-y">{[['business', 'Business Management', BriefcaseBusiness, '/shop/business'], ['settings', 'Settings', Settings, '/shop/settings']].map(([id, label, Icon, path]) => <button key={id} data-testid={`more-${id}`} className="flex w-full items-center gap-4 text-left py-6" onClick={() => navigate(path)}><Icon size={25} className="text-emerald-700 shrink-0" /><span className="flex-1 font-medium">{label}</span><ChevronRight size={18} /></button>)}</div></div></main>;
}
