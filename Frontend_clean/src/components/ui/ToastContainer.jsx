import { AnimatePresence, motion } from 'framer-motion';
import { useUI } from '../../context/UIContext';

// Container global des toasts, à placer une seule fois (par ex. dans App ou DashboardLayout).

export default function ToastContainer() {
  const { toasts, removeToast } = useUI();

  return (
    <div className="fixed bottom-4 right-4 z-50 space-y-2 w-72">
      <AnimatePresence>
        {toasts.map((toast) => (
          <motion.div
            key={toast.id}
            initial={{ opacity: 0, y: 12, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8, scale: 0.95 }}
            className="glass-panel px-4 py-3 text-sm flex justify-between items-start text-slate-900"
          >
            <div>
              <div className="font-medium mb-1">{toast.title}</div>
              {toast.message && <div className="text-xs text-slate-600">{toast.message}</div>}
            </div>
            <button
              onClick={() => removeToast(toast.id)}
              className="ml-3 text-xs text-slate-600 hover:text-slate-900"
            >
              Fermer
            </button>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}

