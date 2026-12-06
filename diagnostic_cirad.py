"""Diagnostic de l'asset du CIRAD dans Earth Engine : bandes, emprise, valeur à Kaolack."""
import ee

ee.Initialize(project='memoire-516902')
img = ee.Image('projects/memoire-516902/assets/senegal_theta_a_mm_interp_0_20cm_mask')
pt = ee.Geometry.Point([-16.07, 14.15])

print('Bandes :', img.bandNames().getInfo())
print('Emprise :', img.geometry().bounds().getInfo()['coordinates'])
print('Valeur au centre de Kaolack :', img.reduceRegion(ee.Reducer.first(), pt, 30).getInfo())
print('Min et max sur 10 km :',
      img.reduceRegion(ee.Reducer.minMax(), pt.buffer(10000), 100).getInfo())