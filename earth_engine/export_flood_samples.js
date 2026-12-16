// Run in the Google Earth Engine Code Editor.
// DFO 4665, northeast India, 2–10 August 2018.
var eventId = 4665;
var candidates = ee.ImageCollection('GLOBAL_FLOOD_DB/MODIS_EVENTS/V1')
  .filter(ee.Filter.eq('id', eventId));

print('Candidate DFO IDs', candidates.aggregate_array('id'));
print('Inspect event metadata and footprints', candidates);

if (eventId !== null) {
  var event = ee.Image(candidates.filter(ee.Filter.eq('id', eventId)).first());
  var area = event.geometry();
  Map.centerObject(area, 7);
  var elevation = ee.Image('USGS/SRTMGL1_003').select('elevation');
  var valid = event.select('clear_views').gte(2)
    .and(event.select('jrc_perm_water').eq(0));
  var label = event.select('flooded').toByte();
  var stack = label
    .addBands(elevation.rename('elevation_m'))
    .addBands(ee.Terrain.slope(elevation).rename('slope_deg'))
    .addBands(ee.Image.pixelLonLat())
    .updateMask(valid);
  var samples = stack.stratifiedSample({
    numPoints: 1500,
    classBand: 'flooded',
    region: area,
    scale: 250,
    seed: 42,
    tileScale: 4,
    geometries: true
  }).map(function (point) {
    return point.set({
      event_id: event.get('id'),
      date: event.date().format('yyyy-MM-dd')
    });
  });

  print('Selected event', event);
  print('Sample class counts', samples.aggregate_histogram('flooded'));
  print('Sample preview', samples.limit(5));
  Map.addLayer(label.selfMask(), {palette: ['blue']}, 'Observed flood extent');
  Export.table.toDrive({
    collection: samples,
    description: 'flood_samples',
    fileFormat: 'CSV',
    selectors: ['event_id', 'date', 'longitude', 'latitude',
      'elevation_m', 'slope_deg', 'flooded']
  });
}
