import { Card, PageHead } from "../components/ui"

export default function Profile() {
  return (
    <>
      <PageHead title="Profile" sub="Your account and preferences. Not saved yet.">
        <button className="btn">Save changes</button>
      </PageHead>
      <Card>
        <div className="row"><span className="av">FL</span><div><h2>Your name</h2><p>Developer</p></div></div>
        <div className="row">
          <label className="grow1">Full name<input className="in" /></label>
          <label className="grow1">Email<input className="in" type="email" /></label>
        </div>
        <div className="row">
          <label className="grow1">Team<input className="in" /></label>
          <label className="grow1">Start page
            <select className="in"><option>Dashboard</option><option>New bug</option></select>
          </label>
        </div>
      </Card>
    </>
  )
}