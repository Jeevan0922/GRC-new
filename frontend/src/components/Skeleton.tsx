export function SkeletonCard() {
  return (
    <div className="bg-white rounded-2xl shadow p-5 animate-pulse">
      <div className="h-8 bg-slate-200 rounded w-16 mx-auto mb-2" />
      <div className="h-4 bg-slate-100 rounded w-24 mx-auto" />
    </div>
  )
}

export function SkeletonRow() {
  return (
    <div className="px-6 py-4 animate-pulse flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="h-4 bg-slate-200 rounded w-20" />
        <div className="h-4 bg-slate-200 rounded w-48" />
        <div className="h-4 bg-slate-100 rounded w-16" />
      </div>
      <div className="flex items-center gap-2">
        <div className="h-6 bg-slate-200 rounded-full w-16" />
        <div className="h-6 bg-slate-200 rounded-full w-20" />
        <div className="h-4 bg-slate-100 rounded w-8" />
      </div>
    </div>
  )
}

export function SkeletonChart() {
  return (
    <div className="bg-white rounded-2xl shadow p-6 animate-pulse">
      <div className="h-5 bg-slate-200 rounded w-40 mb-4" />
      <div className="h-48 bg-slate-100 rounded-xl" />
    </div>
  )
}
