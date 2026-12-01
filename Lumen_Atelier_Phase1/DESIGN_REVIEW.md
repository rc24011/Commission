# Lumen Atelier — Phase 1 Design Review Checklist

## Public commission page
- [ ] Main offering reads as anime-style profile pictures.
- [ ] Other digital artwork and character illustrations are clearly welcomed.
- [ ] Starting price is shown as RM50.
- [ ] The old "Commissions are open" availability message is absent.
- [ ] The old "New orders are confirmed personally through WhatsApp" line is absent.
- [ ] Start your commission opens WhatsApp with a pre-filled enquiry.
- [ ] View your order leads to the client login screen.
- [ ] Commission journey follows WhatsApp discussion → agreement → artist creates order and sends invitation → customer tracks online.

## Public portfolio
- [ ] Image cards show artwork previews and category filters.
- [ ] The Process videos filter shows the sample process reel.
- [ ] The video plays with native controls on mobile and desktop.
- [ ] Timestamp buttons seek to the corresponding video moments.

## Artist portfolio manager (`/studio/portfolio`)
- [ ] Existing image entries can be previewed and edited.
- [ ] New image entries can be selected and previewed.
- [ ] Video can be selected and previewed.
- [ ] Video chapters can be entered as `MM:SS Chapter title`, one per line.
- [ ] Publish/unpublish and remove actions update the current page preview.
- [ ] Mobile layout remains usable without horizontal overflow.

## Responsive review
Test at approximately 360px, 390px, 430px, 768px, 1024px and 1440px widths.
- [ ] Mobile menu opens and closes.
- [ ] Buttons and form controls are comfortably tappable.
- [ ] Artwork and video previews fit the viewport.
- [ ] Artist order and portfolio cards do not require horizontal scrolling.

## Scope reminder
Phase 1 is a visual prototype. Edits, uploads, invitations and order records are not persisted. Database, authentication, private file access and permanent artist portfolio publishing belong to Phase 2.
