import './DestinationDetails.css'
import { t } from './i18n/locale'
import QuestDetailsPage from './QuestDetailsPage'
import { getActiveDestination, getDestination, isDestinationsManaged } from './data/destinations'
import { usePlaceCatalogState } from './lib/placeContent'

export default function DestinationDetails({ id }: { id: string }) {
  const { loading } = usePlaceCatalogState()
  const place = isDestinationsManaged() ? getActiveDestination(id) : getDestination(id)
  if (place) return <QuestDetailsPage id={id} />
  if (loading) return <main className="screen-page"><p role="status">{t("Đang tải thông tin địa điểm…")}</p></main>
  return <main className="screen-page"><h1>{t("Không tìm thấy điểm đến")}</h1><a href="#/map">{t("← Bản đồ")}</a></main>
}
