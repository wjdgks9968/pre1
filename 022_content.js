// 실제 자료를 확인한 경우에만 경로와 설명을 변경합니다.
window.PRESENTATION = {
  workUrl: 'https://suwonmap.netlify.app/',
  assets: {
    printMap: null,
    mapOverview: {src:'assets/022_map_actual.png',alt:'현재 공개된 수원 스트레스 위험 지도. 왼쪽 위 기획 의도, 오른쪽 위 범례, 지도 오른쪽 장소 목록 영역이 보입니다.'},
    mapAnnotated: {src:'assets/022_map_actual.png',alt:'현재 작품 화면을 바탕으로 친구가 먼저 살펴본 기획 의도, 범례, 장소 목록 영역을 주석으로 표시합니다.'},
    addPlace: null,
    placeResult: null
  },
  // 주석 좌표는 실제 캡처를 확인한 뒤 설정합니다.
  annotations: {intent:{x:16,y:16},legend:{x:82,y:18},list:{x:89,y:34}}
};
