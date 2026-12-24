# Linebook flight index

Small daily files that map airline callsigns to aircraft registrations, used by
the Linebook app to fill in the registration of each flight.

`data/<AIRLINE>/<YYYY-MM-DD>.json` (UTC day):

```
{ "JBU1234": [[registration, type, first_seen, last_seen, first_lat, first_lon, last_lat, last_lon], ...] }
```

A GitHub Action builds yesterday's file twice a day from the public
[adsb.lol](https://adsb.lol) globe-history archive.

Data source: adsb.lol, available under the
[Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
This index is a derived database and is shared under the same license.
