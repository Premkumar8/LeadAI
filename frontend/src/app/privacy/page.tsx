import { LegalShell, Section } from "../legal";

export default function PrivacyPage() {
  return (
    <LegalShell title="Privacy Notice">
      <Section heading="1. Who we are">
        <p>[Company legal name], [registered address], is the controller of the personal data processed in this system for Swamy Jewellery. Contact: [privacy contact email].</p>
      </Section>
      <Section heading="2. What we process">
        <p>Staff accounts: name, work email, role and login activity. Customer records: name, phone number, email address, area, purchase and enquiry history, and notes from telecalling calls.</p>
      </Section>
      <Section heading="3. Why we process it">
        <p>To manage enquiries and sales, to contact customers who have given their details, and to keep accurate sales records. [Lawful basis for each purpose — to be confirmed by counsel.]</p>
      </Section>
      <Section heading="4. Masking on screen">
        <p>Phone numbers and email addresses are partly hidden in lists so that they are not visible to anyone glancing at the screen. Call and WhatsApp buttons still use the full number when you need to contact a customer.</p>
      </Section>
      <Section heading="5. Who can see data">
        <p>Only signed-in staff can access customer data. Administrators manage staff accounts and roles. Access is logged where the system supports it.</p>
      </Section>
      <Section heading="6. Retention">
        <p>[Retention periods to be set by the business.] Customers can ask us to correct or delete their data.</p>
      </Section>
      <Section heading="7. Your rights">
        <p>Depending on where you live, you may have rights to access, correct, delete, restrict or port your data, and to object to processing. Contact [privacy contact email] to use them.</p>
      </Section>
      <Section heading="8. Security">
        <p>Passwords are stored as one-way hashes. Access requires a signed-in account, and admin-only actions are enforced on the server.</p>
      </Section>
    </LegalShell>
  );
}
