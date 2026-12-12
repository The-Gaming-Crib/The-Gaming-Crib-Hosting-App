import Foundation

/// Checks every minute whether the panels answer, so a banner can say when one is down.
final class Health: ObservableObject {
    @Published var down: Set<String> = []
    private var timer: Timer?

    func start(_ panels: [Panel]) {
        timer?.invalidate()
        down = down.filter { id in panels.contains { $0.id == id } }
        check(panels)
        timer = Timer.scheduledTimer(withTimeInterval: 60, repeats: true) { [weak self] _ in
            self?.check(panels)
        }
    }

    private func check(_ panels: [Panel]) {
        for panel in panels {
            let request = URLRequest(url: panel.url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 10)
            URLSession.shared.dataTask(with: request) { [weak self] _, response, error in
                let status = (response as? HTTPURLResponse)?.statusCode ?? 200
                let up = error == nil && status < 500
                DispatchQueue.main.async {
                    if up { self?.down.remove(panel.id) } else { self?.down.insert(panel.id) }
                }
            }.resume()
        }
    }
}
