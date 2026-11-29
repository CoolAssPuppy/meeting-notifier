// The sample day the launch clip shows: Monday, December 14, at 9:45 AM, 15 minutes before
// the first meeting, so the menu bar, the notification and the popover all agree. The same
// day the App Store set uses. Change the clip's meetings here, never in the rendered video.

export const CLOCK = { day: "Mon Dec 14", before: "9:44 AM", after: "9:45 AM", updated: "Updated 9:45" };

/** The status item's title before and after the countdown ticks over (AppDelegate+MenuBar). */
export const STATUS = { before: "Design review (in 16m)", after: "Design review (in 15m)", service: "zoom" };

/** The reminder NotificationManager posts. */
export const REMINDER = { title: "Design review", body: "Starts in 15 minutes" };

// Calendar colors are the user's own calendars, not the brand.
const WORK = "#3B82F6"; // brand: keep (sample Work calendar color)
const PERSONAL = "#22C55E"; // brand: keep (sample Personal calendar color)
const SALES = "#A855F7"; // brand: keep (sample Sales calendar color)

/** Today's meetings, top to bottom, as MeetingRow shows them. */
export const MEETINGS = [
  { id: "design", time12: "10:00 AM", range: "10:00 AM – 10:30 AM", title: "Design review", calendar: "Work", attendees: 6, service: "zoom", color: WORK, soon: "IN 15 MIN" },
  { id: "sync", time12: "11:30 AM", range: "11:30 AM – 12:00 PM", title: "Weekly sync with Priya", calendar: "Work", attendees: 4, service: "meet", color: WORK },
  { id: "lunch", time12: "1:00 PM", range: "1:00 PM – 2:00 PM", title: "Lunch with Maya", calendar: "Personal", attendees: 2, service: null, color: PERSONAL, location: "Tartine Manufactory, 595 Alabama St", leave: "Leave at 12:32 PM to arrive in time" },
  { id: "acme", time12: "3:00 PM", range: "3:00 PM – 3:45 PM", title: "Customer call: Acme Corp", calendar: "Sales", attendees: 8, service: "teams", color: SALES },
  { id: "allhands", time12: "4:30 PM", range: "4:30 PM – 5:00 PM", title: "Company all-hands", calendar: "Work", attendees: 120, service: "webex", color: WORK },
];

/** The meeting tools row, left to right. */
export const TOOLS = [
  { id: "meet", label: "Google Meet" },
  { id: "zoom", label: "Zoom" },
  { id: "teams", label: "Microsoft Teams" },
  { id: "webex", label: "Webex" },
];

/** TranscriptionBannerView while recording: the meeting, and the elapsed time when the shot opens. */
export const RECORDING = { title: "Design review", service: "Zoom", elapsed: 12 * 60 + 4 };
