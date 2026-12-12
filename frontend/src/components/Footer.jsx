export default function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-2 px-4 py-6 text-sm text-slate-500 sm:flex-row sm:px-6">
        <p className="font-medium text-slate-700">EventPulse Ticket Booking System</p>
        <p>Built with React, Tailwind CSS, FastAPI &amp; SQLite</p>
      </div>
    </footer>
  )
}
