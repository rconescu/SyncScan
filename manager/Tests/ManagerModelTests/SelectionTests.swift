import XCTest
import ManagerShared
@testable import SyncScanManager

final class SelectionTests:XCTestCase {
    @MainActor func testFailedFordImportQueuesReviewRefreshWithoutLosingDeviceOrError() throws {
        let folder=FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at:folder) }
        let m=ManagerModel();m.runtime=try Runtime(resources:folder,home:folder,repository:folder)
        m.busy=true;m.selectedDevice="disk90"
        m.failedFordImport(ManagerError.message("Original scan saved; review required."))
        XCTAssertTrue(m.needsScan);XCTAssertTrue(m.busy);XCTAssertTrue(m.failed)
        XCTAssertEqual(m.message,"Original scan saved; review required.")
        XCTAssertEqual(m.selectedDevice,"disk90");XCTAssertNil(m.formatPlan)
    }

    @MainActor func testVehicleSelectionSurvivesRestartAndStaleProfileFallsBackSafely() throws {
        let folder=FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at:folder);UserDefaults.standard.removeObject(forKey:"selectedVehicle:"+folder.path) }
        let runtime=try Runtime(resources:folder,home:folder,repository:folder)
        let first=ManagerModel();first.runtime=runtime
        first.apply(["profiles":[["id":"one"],["id":"two"]]])
        first.selectedProfile="two"
        let restarted=ManagerModel();restarted.runtime=runtime
        restarted.apply(["profiles":[["id":"one"],["id":"two"]]])
        XCTAssertEqual(restarted.selectedProfile,"two")
        restarted.apply(["profiles":[["id":"one"]]])
        XCTAssertEqual(restarted.selectedProfile,"one")
        XCTAssertNil(restarted.formatPlan);XCTAssertEqual(restarted.selectedDevice,"")
    }

    @MainActor func testMountRetriesAreBoundedAndResetAfterAHealthyRefresh() {
        let m=ManagerModel()
        XCTAssertEqual(m.nextImportRetryDelay(true),0.5)
        XCTAssertEqual(m.nextImportRetryDelay(true),1.5)
        XCTAssertEqual(m.nextImportRetryDelay(true),3)
        XCTAssertNil(m.nextImportRetryDelay(true))
        XCTAssertNil(m.nextImportRetryDelay(false))
        XCTAssertEqual(m.nextImportRetryDelay(true),0.5)
        m.stopMonitoring()
    }
    @MainActor func testSecondDriveCancelsAnAutomaticChoiceButKeepsAnExplicitChoice() {
        let m=ManagerModel();let first:[String:Any]=["device":"disk90","fingerprint":"a","eligible":true]
        let second:[String:Any]=["device":"disk91","fingerprint":"b","eligible":true]
        m.apply(["drives":[first]]);XCTAssertEqual(m.selectedDevice,"disk90")
        m.formatPlan=["fingerprint":"a"]
        m.apply(["drives":[first,second]]);XCTAssertEqual(m.selectedDevice,"");XCTAssertNil(m.formatPlan)
        m.selectDrive(first);m.apply(["drives":[first,second]])
        XCTAssertEqual(m.selectedDevice,"disk90")
    }
    @MainActor func testSilentScanDoesNotStealBusyStateOrSelection() {
        let m=ManagerModel();m.busy=false
        m.apply(["profiles":[["id":"p","model":"Synthetic"]],"drives":[["device":"disk90","fingerprint":"first","eligible":true]]])
        XCTAssertEqual(m.selectedDevice,"disk90");XCTAssertFalse(m.busy)
        m.scan();XCTAssertFalse(m.busy)
        m.apply(["profiles":m.profiles,"drives":m.drives]);XCTAssertEqual(m.selectedDevice,"disk90")
    }
    @MainActor func testMultipleDisksRequireSelectionAndIdentityChangesCancelConfirmation() {
        let m=ManagerModel();let first:[String:Any]=["device":"disk90","fingerprint":"a","eligible":true]
        let second:[String:Any]=["device":"disk91","fingerprint":"b","eligible":true]
        m.apply(["drives":[first,second]]);XCTAssertEqual(m.selectedDevice,"")
        m.selectDrive(first);m.formatPlan=["fingerprint":"a"]
        m.apply(["drives":[["device":"disk90","fingerprint":"replacement","eligible":true],second]])
        XCTAssertNil(m.formatPlan);XCTAssertEqual(m.selectedDevice,"");XCTAssertTrue(m.failed)
        m.apply(["drives":[second]]);XCTAssertEqual(m.selectedDevice,"")
        m.selectDrive(second);XCTAssertEqual(m.selectedDevice,"disk91");XCTAssertFalse(m.failed);XCTAssertEqual(m.message,"")
    }
    @MainActor func testReturnedDeviceCannotRetainOldReadyAndEjectedState() {
        let m=ManagerModel();m.ready=["device":"disk90"]
        m.apply(["drives":[["device":"disk90","fingerprint":"returned","eligible":true]]])
        XCTAssertNil(m.ready);XCTAssertTrue(m.message.contains("USB detected again"))
    }
    @MainActor func testExpiredConfirmationStopsBeforeAuthorization() {
        let m=ManagerModel();m.formatPlan=["expires":Date().timeIntervalSince1970-1];m.formatPreviewOnly=false
        m.confirmFormatting();XCTAssertNil(m.formatPlan);XCTAssertTrue(m.failed);XCTAssertFalse(m.busy)
    }
    @MainActor func testRemovalAndCancellationNeverRememberAuthorization() {
        let m=ManagerModel();let d:[String:Any]=["device":"disk90","fingerprint":"a","eligible":true]
        m.apply(["drives":[d]]);m.reviewFormatting();XCTAssertTrue(m.formatPreviewOnly)
        m.cancelFormatting();XCTAssertNil(m.formatPlan)
        m.formatPlan=["fingerprint":"a"];m.apply(["drives":[]]);XCTAssertNil(m.formatPlan)
        m.apply(["drives":[d]]);XCTAssertEqual(m.selectedDevice,"")
    }
}
