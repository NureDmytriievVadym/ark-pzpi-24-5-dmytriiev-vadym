// ============================================================================
// ПЗ2. Методи рефакторингу коду програмного забезпечення (Доповідь 2)
//
// Метод: Duplicate Observed Data
//        (Дублювання видимих даних)
//
// Вихідний проєкт: of-server-browser (Qt-браузер серверів Open Fortress)
// Вихідні файли: mainwindow.cpp, servertablemodel.h, servertablemodel.cpp
//
//   "До"    - MainWindow::OnServerUpdated, рядки 408-474 у версії до
//             рефакторингу (гілка master, коміт 959693d): десять комірок
//             QTableWidget як друга копія даних ServerInfo.
//   "Після" - чинна версія на гілці refactor/pz2: модель читає ServerInfo*
//             безпосередньо, оновлення зводиться до сигналу dataChanged.
//
// Перевірка: збірка CMake з Qt 6.12 без помилок і попереджень, запуск
// з QT_QPA_PLATFORM=offscreen, тести моделі та стенд із реальним MainWindow.
//
// Походження: код узято з репозиторію без змін.
// ============================================================================


// ---------------------------------------------------------------------------
// До: гілка master, mainwindow.cpp, рядки 408-474
// ---------------------------------------------------------------------------

void MainWindow::OnServerUpdated(ServerInfo* pServer) {
	QTableWidget* pTable = this->findChild<QTableWidget*>("tableServers");

	for(int i = 0; i < pTable->rowCount(); ++i) {
		QTableWidgetItem* pInternalID = pTable->item(i, 0);
		if(!pInternalID) {
			OnServerReady(pServer);
			return;
		}
		if(pInternalID->data(Qt::DisplayRole) == pServer->m_iInternalID) {
			QTableWidgetItem* pPassworded = pTable->item(i, 1);
			QTableWidgetItem* pVAC = pTable->item(i, 2);
			QTableWidgetItem* pName = pTable->item(i, 3);
			QTableWidgetItem* pBots = pTable->item(i, 4);
			QTableWidgetItem* pPlayers = pTable->item(i, 5);
			QTableWidgetItem* pMaxPlayers = pTable->item(i, 6);
			QTableWidgetItem* pMap = pTable->item(i, 7);
			QTableWidgetItem* pPing = pTable->item(i, 8);
			QTableWidgetItem* pTags = pTable->item(i, 9);

			if(!pPassworded || !pVAC || !pName || !pBots || !pPlayers || !pMaxPlayers || !pMap || !pPing || !pTags) {
				OnServerReady(pServer);
				return;
			}

			if(pServer->m_bPassworded)
                pPassworded->setIcon(m_iconPassworded);
			else
                pPassworded->setText("");
			if(pServer->m_bVAC)
                pVAC->setIcon(m_iconVAC);
			else
				pVAC->setText("");
			pName->setText(pServer->m_strName);
			pBots->setData(Qt::DisplayRole, pServer->m_iBots);
			pPlayers->setData(Qt::DisplayRole, pServer->m_iPlayers);
			pMaxPlayers->setData(Qt::DisplayRole, pServer->m_iMaxPlayers);
			pMap->setText(pServer->m_strMap);
			pPing->setData(Qt::DisplayRole, pServer->m_iLatencyMs);
			pTags->setText(pServer->m_strTags);

			on_tableServers_itemSelectionChanged();

			if(!m_pPopulatedServer) {
				m_pPopulatedServer = pServer;
			} else {
				if(pServer->m_iPlayers - pServer->m_iBots > m_pPopulatedServer->m_iPlayers - m_pPopulatedServer->m_iBots) {
					m_pPopulatedServer = pServer;
				}
			}

			if(pServer == m_pPopulatedServer || !m_pPopulatedServer) {
				UpdateConnectActions();
			}

			if(m_Config.m_bEnableNotifications && !m_bNotificationsOnCooldown) {
				if(pServer->m_iPlayers - pServer->m_iBots >= m_Config.m_iNotificationPlayerThreshold) {
					m_aQueuedNotifServers.push_back(pServer);
					QTimer::singleShot(1000, this, &MainWindow::MakeNotification);
				}
			}
			return;
		}
	}

	on_tableServers_itemSelectionChanged();
}

// ---------------------------------------------------------------------------
// Після: гілка refactor/pz2, servertablemodel.h + servertablemodel.cpp
// ---------------------------------------------------------------------------

#ifndef SERVERTABLEMODEL_H
#define SERVERTABLEMODEL_H

#include <QAbstractTableModel>
#include <QIcon>
#include <vector>
#include "querymaster.h"

// Read-only table model over the server list owned by MainWindow/QueryMaster.
// The table is only a view: the server data lives in ServerInfo and is not
// duplicated into table items anymore.
class ServerTableModel : public QAbstractTableModel
{
    Q_OBJECT

public:
    enum Column {
        ColumnInternalID = 0,
        ColumnPassworded,
        ColumnVAC,
        ColumnHostname,
        ColumnBots,
        ColumnPlayers,
        ColumnMaxPlayers,
        ColumnMap,
        ColumnPing,
        ColumnTags,
        ColumnCount
    };

    explicit ServerTableModel(QObject* pParent = nullptr);

    int rowCount(const QModelIndex& hParent = QModelIndex()) const override;
    int columnCount(const QModelIndex& hParent = QModelIndex()) const override;
    QVariant data(const QModelIndex& hIndex, int iRole = Qt::DisplayRole) const override;
    QVariant headerData(int iSection, Qt::Orientation hOrientation, int iRole = Qt::DisplayRole) const override;
    void sort(int iColumn, Qt::SortOrder hOrder = Qt::AscendingOrder) override;

    // the model does not take ownership of the list, it just points at it
    void setServers(std::vector<ServerInfo*>* pServers);
    // the icons are created by MainWindow, so they have to be handed over here
    void setIcons(const QIcon& iconPassworded, const QIcon& iconVAC);

    ServerInfo* serverAt(int iRow) const;
    int indexOfServer(const ServerInfo* pServer) const;
    // notifies the views that the data of a single server has changed
    void refreshServer(ServerInfo* pServer);
    // adds a server to the observed list and to the model
    void appendServer(ServerInfo* pServer);

private:
    static bool IsNumericColumn(int iColumn);
    static qint64 NumericValue(const ServerInfo* pServer, int iColumn);
    static QString SortText(const ServerInfo* pServer, int iColumn);

    std::vector<ServerInfo*>* m_pServers = nullptr;
    QIcon m_iconPassworded;
    QIcon m_iconVAC;
};

#endif // SERVERTABLEMODEL_H

// --- servertablemodel.cpp ---

QVariant ServerTableModel::data(const QModelIndex& hIndex, int iRole) const
{
	if(!hIndex.isValid())
		return QVariant();

	ServerInfo* pServer = serverAt(hIndex.row());
	if(!pServer)
		return QVariant();

	if(iRole == Qt::DecorationRole) {
		if(hIndex.column() == ColumnPassworded && pServer->m_bPassworded)
			return m_iconPassworded;
		if(hIndex.column() == ColumnVAC && pServer->m_bVAC)
			return m_iconVAC;
		return QVariant();
	}

	if(iRole != Qt::DisplayRole)
		return QVariant();

	switch(hIndex.column()) {
	case ColumnInternalID:
		return pServer->m_iInternalID;
	case ColumnHostname:
		return pServer->m_strName;
	case ColumnBots:
		return static_cast<int>(pServer->m_iBots);
	case ColumnPlayers:
		return static_cast<int>(pServer->m_iPlayers);
	case ColumnMaxPlayers:
		return static_cast<int>(pServer->m_iMaxPlayers);
	case ColumnMap:
		return pServer->m_strMap;
	case ColumnPing:
		return QVariant::fromValue(pServer->m_iLatencyMs);
	case ColumnTags:
		return pServer->m_strTags;
	default:
		return QVariant();
	}
}

void ServerTableModel::refreshServer(ServerInfo* pServer)
{
	int iRow = indexOfServer(pServer);
	if(iRow < 0)
		return;

	emit dataChanged(index(iRow, 0), index(iRow, ColumnCount - 1));
}
