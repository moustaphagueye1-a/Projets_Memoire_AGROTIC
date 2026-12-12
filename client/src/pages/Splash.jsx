import { useEffect, useState } from 'react'

export default function Splash() {
  const [progress, setProgress] = useState(10)

  useEffect(() => {
    const timer = setTimeout(() => setProgress(100), 100)
    return () => clearTimeout(timer)
  }, [])

  return (
    <div className="fixed inset-0 bg-primary">
      <img
        src="/chargement.jpg"
        alt="AGRI-ALERTE : la technologie au service de vos décisions agricoles"
        className="w-full h-full object-contain landscape:object-fill"
      />

      {/* La barre est posée sur l'image, tout en bas */}
      <div className="absolute bottom-2 left-1/2 -translate-x-1/2 w-64 h-1.5 rounded-full bg-white/30 overflow-hidden">
        <div
          className="h-full bg-white transition-all ease-out"
          style={{ width: `${progress}%`, transitionDuration: '3300ms' }}
        />
      </div>
    </div>
  )
}