import { Link } from 'react-router-dom';
import { BrandMark } from '../components/brand/BrandMark';

export default function NotFoundPage() {
  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center text-center space-y-3">
      <div className="flex items-center gap-3">
        <BrandMark size="sm" />
        <div className="text-5xl font-semibold text-profolio-green">404</div>
      </div>
      <p className="text-sm text-slate-400">La page que vous recherchez n’existe pas.</p>
      <Link
        to="/"
        className="mt-2 px-4 py-2 rounded-full bg-profolio-green text-slate-950 text-sm font-medium hover:bg-profolio-greenDark"
      >
        Revenir à l’accueil
      </Link>
    </div>
  );
}

