import * as maplibregl from 'https://unpkg.com/maplibre-gl@6.20.0/dist/maplibre-gl.mjs';

(() => {
  const chartElement = document.getElementById('graficoPredios');
  if (chartElement && window.Chart) {
    const chartText = getComputedStyle(document.documentElement)
      .getPropertyValue('--app-text')
      .trim();
    const chartSurface = getComputedStyle(document.documentElement)
      .getPropertyValue('--app-surface')
      .trim();
    const prediosChart = new Chart(chartElement, {
      type: 'doughnut',
      data: {
        labels: JSON.parse(chartElement.dataset.labels || '[]'),
        datasets: [{
          data: JSON.parse(chartElement.dataset.values || '[]'),
          backgroundColor: ['#26775b', '#d3a145', '#8a9a90', '#bb6257'],
          borderColor: chartSurface,
          borderWidth: 3,
        }],
      },
      options: {
        responsive: true,
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              color: chartText,
              padding: 18,
              usePointStyle: true,
              pointStyle: 'circle',
            },
          },
        },
      },
    });

    document.addEventListener('bosque:themechange', () => {
      const styles = getComputedStyle(document.documentElement);
      prediosChart.options.plugins.legend.labels.color = styles
        .getPropertyValue('--app-text')
        .trim();
      prediosChart.data.datasets[0].borderColor = styles
        .getPropertyValue('--app-surface')
        .trim();
      prediosChart.update();
    });
  }

  const mapElement = document.getElementById('mapa');
  if (mapElement) {
    const sitios = JSON.parse(mapElement.dataset.predios || '[]');
    const estiloClaro = 'https://tiles.openfreemap.org/styles/liberty';
    const mapa = new maplibregl.Map({
      container: mapElement,
      style: estiloClaro,
      center: [-71, -37.5],
      zoom: 5,
      attributionControl: true,
    });
    mapa.addControl(new maplibregl.NavigationControl(), 'top-right');

    const bounds = new maplibregl.LngLatBounds();
    sitios.forEach(([latitud, longitud, nombre]) => {
      const marcador = document.createElement('button');
      marcador.className = 'map-marker';
      marcador.type = 'button';
      marcador.setAttribute('aria-label', `Mostrar predio ${nombre}`);
      marcador.title = nombre;

      const popup = document.createElement('span');
      popup.textContent = nombre;
      const contenidoPopup = document.createElement('div');
      contenidoPopup.append(popup);

      new maplibregl.Marker({element: marcador})
        .setLngLat([longitud, latitud])
        .setPopup(new maplibregl.Popup({offset: 24}).setDOMContent(contenidoPopup))
        .addTo(mapa);
      bounds.extend([longitud, latitud]);
    });

    mapa.once('load', () => {
      if (sitios.length > 1) {
        mapa.fitBounds(bounds, {padding: 36, maxZoom: 10});
      } else if (sitios.length === 1) {
        mapa.setCenter([sitios[0][1], sitios[0][0]]);
        mapa.setZoom(10);
      }
    });

    mapa.on('error', (event) => {
      if (!event.error) return;
      console.error('No se pudo cargar el mapa forestal:', event.error);
      mapElement.setAttribute('aria-label', 'No se pudo cargar el mapa; consulta la lista de coordenadas a continuación.');
    });
  }
})();
